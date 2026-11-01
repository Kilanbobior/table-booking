"""Автоматический grabber книг о Шерлоке Холмсе из Project Gutenberg.

Правила Project Gutenberg для программ (gutenberg.org/policy/robot_access.html): сайт — только для людей;
программам разрешены (1) машиночитаемый каталог и (2) зеркала. Grabber соблюдает это:

  каталог pg_catalog.csv.gz ──► отбор (автор, тема «Holmes, Sherlock», язык, тип Text)
        ──► одна редакция на название ──► зеркало (pause ≥ 2 c) ──► .txt ──► очистка от шапки/лицензии PG
        ──► книги-документы ──► manifest (new / changed / unchanged / deleted / duplicate)

  * новые книги находятся сами: каталог обновляется ежедневно, отбор идёт по метаданным, а не по списку id;
  * изменённые — по sha256 текста (PG регулярно исправляет опечатки и пересобирает файлы);
  * дубли: несколько редакций одного названия (иллюстрированное издание, повторный набор) → одна, остальные
    помечаются duplicate; отдельные рассказы, уже входящие в сборник, отсеиваются на этапе разбиения на рассказы;
  * каталог кэшируется (по умолчанию на сутки), сырые файлы книг сохраняются в data/raw/books/;
  * несколько зеркал по очереди, ретраи с паузой; без сети — работа по сохранённым копиям.
"""
from __future__ import annotations

import csv
import gzip
import io
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import requests

from src.common import get_logger, path, read_json, sha256, write_json, write_jsonl

log = get_logger("grabber")
START = re.compile(r"^\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG EBOOK.*$", re.M | re.I)
END = re.compile(r"^\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG EBOOK.*$", re.M | re.I)


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def norm_title(t: str) -> str:
    t = re.sub(r"[\"“”'’_]", "", t.lower())
    t = re.sub(r"\b(illustrated|the)\b", " ", t)
    return re.sub(r"\W+", " ", t).strip()


def strip_boilerplate(text: str) -> str:
    """Текст между «*** START OF THE PROJECT GUTENBERG EBOOK …» и «*** END OF …»."""
    text = text.replace("\r\n", "\n").lstrip("﻿")
    s, e = START.search(text), END.search(text)
    return text[s.end() if s else 0: e.start() if e else len(text)].strip("\n")


@dataclass
class GrabReport:
    started_at: str
    finished_at: str = ""
    selected: list = field(default_factory=list)
    counts: dict = field(default_factory=dict)
    changed: dict = field(default_factory=dict)
    skipped: list = field(default_factory=list)
    errors: list = field(default_factory=list)

    def summary(self) -> dict:
        return {"started_at": self.started_at, "finished_at": self.finished_at, "selected": self.selected,
                "counts": self.counts, "changed": self.changed, "skipped": self.skipped, "errors": self.errors}


class GutenbergGrabber:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        g = cfg["grabber"]
        self.g = g
        self.raw_dir = path(g["raw_dir"])
        self.manifest_path = self.raw_dir / "manifest.json"
        self.s = requests.Session()
        self.s.headers["User-Agent"] = g.get("user_agent", "lab1-rag-grabber/1.0 (educational)")
        self.delay = g.get("delay", 2.0)
        self._last_request = 0.0

    # ---------- HTTP ----------
    def _get(self, url: str) -> requests.Response | None:
        """GET с паузой между запросами (политика PG: wget -w 2) и ретраями только для сетевых ошибок / 5xx."""
        for attempt in range(1, self.g.get("retries", 3) + 1):
            wait = self.delay - (time.monotonic() - self._last_request)
            if wait > 0:
                time.sleep(wait)
            self._last_request = time.monotonic()
            try:
                r = self.s.get(url, timeout=self.g.get("timeout", 60))
            except requests.RequestException as e:
                log.warning("сетевая ошибка (%s), попытка %d", e, attempt)
                time.sleep(self.g.get("backoff", 2.0) ** attempt)
                continue
            if r.status_code == 200:
                return r
            if r.status_code < 500:
                return None                      # 404/403/… — повтор не поможет
            log.warning("HTTP %d для %s, попытка %d", r.status_code, url, attempt)
            time.sleep(self.g.get("backoff", 2.0) ** attempt)
        return None

    # ---------- каталог ----------
    def catalog(self) -> list[dict]:
        cache = self.raw_dir / "pg_catalog.csv.gz"
        age_h = (time.time() - cache.stat().st_mtime) / 3600 if cache.exists() else 1e9
        if age_h > self.g.get("catalog_max_age_hours", 24):
            r = self._get(self.g["catalog_url"])
            if r is not None:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_bytes(r.content)
                log.info("каталог PG обновлён (%.1f МБ)", len(r.content) / 1e6)
            elif cache.exists():
                log.warning("каталог недоступен — использую сохранённый (%.0f ч)", age_h)
            else:
                raise RuntimeError("каталог Project Gutenberg недоступен, а сохранённой копии нет")
        with gzip.open(cache, "rt", encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def select(self, rows: list[dict]) -> tuple[list[dict], list[dict]]:
        q = self.g["query"]
        pref = [str(x) for x in self.g.get("preferred_ids", [])]
        cand = []
        for r in rows:
            first_author = (r.get("Authors") or "").split(";")[0]
            if r.get("Type") != q.get("type", "Text") or r.get("Language") != q["language"]:
                continue
            if q["author"] not in first_author or q["subject"] not in (r.get("Subjects") or ""):
                continue
            cand.append(r)
        by_title: dict[str, list[dict]] = {}
        for r in cand:
            by_title.setdefault(norm_title(r["Title"]), []).append(r)
        chosen, skipped = [], []
        for t, rs in by_title.items():
            rs.sort(key=lambda r: (r["Text#"] not in pref, pref.index(r["Text#"]) if r["Text#"] in pref else 0,
                                   int(r["Text#"])))
            chosen.append(rs[0])
            skipped += [{"id": r["Text#"], "title": r["Title"], "reason": f"другая редакция «{rs[0]['Title']}» "
                         f"(#{rs[0]['Text#']})"} for r in rs[1:]]
        # сначала предпочтительные (сборники) — при разбиении на рассказы первое вхождение рассказа побеждает
        chosen.sort(key=lambda r: (r["Text#"] not in pref, pref.index(r["Text#"]) if r["Text#"] in pref else 0,
                                   int(r["Text#"])))
        return chosen, skipped

    # ---------- скачивание ----------
    def _mirror_urls(self, book_id: str) -> list[str]:
        d = "/".join(book_id[:-1]) if len(book_id) > 1 else "0"
        urls = []
        for m in self.g["mirrors"]:
            m = m.rstrip("/")
            urls += [f"{m}/cache/epub/{book_id}/pg{book_id}.txt", f"{m}/{d}/{book_id}/{book_id}-0.txt",
                     f"{m}/{d}/{book_id}/{book_id}.txt"]
        return urls

    def download(self, book_id: str) -> tuple[str, str, str | None]:
        for u in self._mirror_urls(book_id):
            r = self._get(u)
            if r is not None and START.search(r.content[:20000].decode("utf-8", "replace")):
                return r.content.decode("utf-8", "replace"), u, r.headers.get("Last-Modified")
        raise RuntimeError(f"книги #{book_id} нет ни на одном зеркале")

    # ---------- manifest ----------
    @staticmethod
    def diff(docs: list[dict], manifest_docs: dict, now: str) -> dict:
        st = {"new": [], "changed": [], "unchanged": [], "deleted": []}
        for d in docs:
            prev = manifest_docs.get(d["document_id"])
            if prev is None or prev.get("status") == "deleted":
                s = "new"
            elif prev["content_hash"] != d["content_hash"]:
                s = "changed"
            else:
                s = "unchanged"
            st[s].append(d["document_id"])
            d["status"] = s
            d["first_seen"] = prev["first_seen"] if prev and s != "new" else now
            d["updated_at"] = (prev or {}).get("updated_at") if s == "unchanged" else now
            manifest_docs[d["document_id"]] = {"content_hash": d["content_hash"], "status": s,
                                               "first_seen": d["first_seen"], "updated_at": d["updated_at"],
                                               "last_seen": now, "title": d["title"], "raw_file": d["raw_file"]}
        current = {d["document_id"] for d in docs}
        for did, rec in manifest_docs.items():
            if did not in current and rec.get("status") != "deleted":
                rec.update(status="deleted", updated_at=now)
                st["deleted"].append(did)
        return st

    # ---------- запуск ----------
    def run(self, offline: bool = False) -> GrabReport:
        now = _now()
        rep = GrabReport(started_at=now)
        manifest = read_json(self.manifest_path, default={}) or {}
        manifest.setdefault("documents", {})
        manifest.setdefault("runs", [])
        books_dir = self.raw_dir / "books"
        books_dir.mkdir(parents=True, exist_ok=True)
        try:
            chosen, skipped = self.select(self.catalog())
        except Exception as e:  # noqa: BLE001
            if not manifest["documents"]:
                raise
            log.warning("каталог недоступен (%s) — беру книги из прошлого запуска", e)
            chosen = [{"Text#": k.split(":")[1], "Title": v["title"], "Issued": "", "Authors": "", "Subjects": ""}
                      for k, v in manifest["documents"].items() if v.get("status") != "deleted"]
            skipped = []
        rep.skipped = skipped
        docs = []
        for r in chosen:
            bid = r["Text#"]
            raw_file = books_dir / f"pg{bid}.txt"
            try:
                if offline:
                    raise RuntimeError("офлайн-режим")
                text, url, last_mod = self.download(bid)
                raw_file.write_text(text, encoding="utf-8")
                mode = "network"
            except Exception as e:  # noqa: BLE001
                if not raw_file.exists():
                    log.error("#%s %s: %s", bid, r["Title"], e)
                    rep.errors.append(f"#{bid}: {e}")
                    continue
                log.warning("#%s: %s — использую сохранённую копию", bid, e)
                text, url, last_mod, mode = raw_file.read_text(encoding="utf-8"), None, None, "cache"
            body = strip_boilerplate(text)
            docs.append({
                "document_id": f"gutenberg:{bid}", "source": "Project Gutenberg", "gutenberg_id": int(bid),
                "title": re.sub(r"\s+", " ", r["Title"]).strip(), "authors": r.get("Authors", ""),
                "issued": r.get("Issued"), "subjects": r.get("Subjects", ""), "language": self.g["query"]["language"],
                "url": f"https://www.gutenberg.org/ebooks/{bid}", "download_url": url, "last_modified": last_mod,
                "raw_file": str(raw_file.relative_to(self.raw_dir)), "fetched": mode,
                "n_words": len(body.split()), "content_hash": sha256(body), "text": body,
            })
            rep.selected.append({"id": bid, "title": r["Title"], "words": len(body.split()), "mode": mode})
            log.info("#%s %-45s %7d слов (%s)", bid, r["Title"][:45], len(body.split()), mode)
        if len(docs) < self.g.get("min_documents", 1):
            raise RuntimeError(f"скачано только {len(docs)} книг")
        st = self.diff(docs, manifest["documents"], now)
        write_jsonl(self.raw_dir / "books.jsonl", docs)
        rep.counts = {k: len(v) for k, v in st.items()} | {"total": len(docs), "skipped_editions": len(skipped)}
        rep.changed = {k: st[k] for k in ("new", "changed", "deleted") if st[k]}
        rep.finished_at = _now()
        manifest["runs"] = (manifest["runs"] + [rep.summary()])[-50:]
        write_json(self.manifest_path, manifest)
        return rep
