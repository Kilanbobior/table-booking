import asyncio
import json
import logging

import httpx
import pytest
import respx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import String, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from booking_common.context import request_id_var
from booking_common.db import init_db, make_engine
from booking_common.errors import AppError, NotFound, install_error_handlers
from booking_common.events import InMemoryBus
from booking_common.http import ServiceClient
from booking_common.logs import JsonFormatter
from booking_common.outbox import Outbox, OutboxRelay, idempotent_handler, outbox_models


def test_json_log_has_required_fields():
    request_id_var.set("rid-1")
    rec = logging.LogRecord("bookings", logging.INFO, __file__, 1, "Booking %s created", ("42",), None)
    rec.booking_id = "42"
    d = json.loads(JsonFormatter("booking-service").format(rec))
    assert {k: d[k] for k in ("service", "level", "request_id", "message", "booking_id")} == {
        "service": "booking-service", "level": "INFO", "request_id": "rid-1", "message": "Booking 42 created",
        "booking_id": "42"}
    assert d["timestamp"].endswith("+00:00")


def test_error_format_and_no_stack_trace():
    app = FastAPI()
    install_error_handlers(app)

    @app.get("/missing")
    async def missing():
        raise NotFound("Thing not found", code="thing_not_found", details={"id": 1})

    @app.get("/boom")
    async def boom():
        raise RuntimeError("secret internals")

    c = TestClient(app, raise_server_exceptions=False)
    r = c.get("/missing")
    assert r.status_code == 404 and r.json()["error"]["code"] == "thing_not_found" and r.json()["error"]["details"]
    r = c.get("/boom")
    assert r.status_code == 500 and r.json()["error"]["code"] == "internal_error"
    assert "secret" not in r.text and "Traceback" not in r.text
    assert c.get("/nope").json()["error"]["code"] == "not_found"


@pytest.mark.asyncio
async def test_service_client_maps_errors():
    c = ServiceClient("restaurant-service", "http://p.test", "tok", timeout=1, retries=1)
    with respx.mock() as m:
        m.get("http://p.test/ok").respond(200, json={"a": 1})
        m.get("http://p.test/conflict").respond(409, json={"error": {"code": "no_tables_available", "message": "no"}})
        m.get("http://p.test/broken").respond(500)
        m.get("http://p.test/slow").mock(side_effect=httpx.ReadTimeout("t"))
        m.post("http://p.test/down").mock(side_effect=httpx.ConnectError("x"))
        assert await c.get("/ok") == {"a": 1}
        assert m.calls[0].request.headers["X-Internal-Token"] == "tok"
        for path, status, code in (("/conflict", 409, "no_tables_available"), ("/broken", 502, "upstream_error"),
                                   ("/slow", 504, "upstream_timeout")):
            with pytest.raises(AppError) as e:
                await c.get(path)
            assert (e.value.status_code, e.value.code) == (status, code)
        with pytest.raises(AppError) as e:
            await c.post("/down")
        assert e.value.status_code == 503
        assert m.routes[3].call_count == 2          # GET повторён (retries=1), POST — нет
        assert m.routes[4].call_count == 1
    await c.close()


class Base(DeclarativeBase):
    pass


@pytest.mark.asyncio
async def test_outbox_publishes_after_commit_and_survives_broker_outage(tmp_path):
    Out, In = outbox_models(Base)
    engine, sm = make_engine(f"sqlite+aiosqlite:///{tmp_path}/o.db")
    await init_db(engine, Base, retries=1)
    bus = InMemoryBus()
    outbox = Outbox(Out, "test-service")
    relay = OutboxRelay(outbox, sm, bus)

    async with sm() as s:                      # транзакция откатилась → события нет
        outbox.add(s, "x.rolled_back", {})
        await s.rollback()
    async with sm() as s:
        outbox.add(s, "x.created", {"n": 1})
        await s.commit()

    async def down(_):
        raise ConnectionError("broker down")
    real, bus.publish = bus.publish, down
    assert await relay.flush() == 0            # брокер недоступен — событие ждёт в таблице
    bus.publish = real
    assert await relay.flush() == 1 and bus.types() == ["x.created"]
    assert await relay.flush() == 0            # повторно не отправляется
    await engine.dispose()


@pytest.mark.asyncio
async def test_idempotent_handler(tmp_path):
    Out, In = outbox_models(Base)
    engine, sm = make_engine(f"sqlite+aiosqlite:///{tmp_path}/i.db")
    await init_db(engine, Base, retries=1)
    calls = []

    async def fn(session, event):
        calls.append(event["event_id"])

    h = idempotent_handler(sm, In, fn)
    ev = {"event_id": "e1", "type": "t", "data": {}}
    await asyncio.gather(h(ev))
    await h(ev)
    assert calls == ["e1"]
    await engine.dispose()


@pytest.mark.asyncio
async def test_idempotent_handler_conflict_with_other_event_is_retried(tmp_path):
    """Два разных события одновременно вставляют строку с одним ключом: проигравшее не должно «потеряться»
    (раньше IntegrityError глушился и событие считалось обработанным)."""
    class Item(Base):
        __tablename__ = "items"
        key: Mapped[str] = mapped_column(String(8), primary_key=True)
        status: Mapped[str] = mapped_column(String(16))

    Out, In = outbox_models(Base)
    engine, sm = make_engine(f"sqlite+aiosqlite:///{tmp_path}/c.db")
    await init_db(engine, Base, retries=1)
    gate = asyncio.Event()

    async def upsert(session, event):
        item = await session.get(Item, "k")
        gate.set() if event["type"] == "b" else await gate.wait()   # оба прочитали «строки нет»
        if item is None:
            session.add(Item(key="k", status=event["type"]))
        else:
            item.status = event["type"]

    h = idempotent_handler(sm, In, upsert)
    ev_a, ev_b = {"event_id": "a1", "type": "a", "data": {}}, {"event_id": "b1", "type": "b", "data": {}}
    res = await asyncio.gather(h(ev_a), h(ev_b), return_exceptions=True)
    assert sum(isinstance(r, IntegrityError) for r in res) == 1        # проигравший получает ошибку → повтор
    for ev, r in zip((ev_a, ev_b), res):
        if isinstance(r, IntegrityError):
            await h(ev)                                                 # повтор шиной
    async with sm() as s:
        assert (await s.scalar(select(Item.status))) in ("a", "b")
        assert len((await s.execute(select(In))).scalars().all()) == 2  # оба события обработаны
    await engine.dispose()
