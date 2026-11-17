"""Имитация внешнего платёжного провайдера (как тестовый режим Stripe): результат задаётся тестовым токеном
карты. Настоящие номера карт система не принимает и не хранит.

  tok_visa, tok_mastercard   → успех
  tok_declined               → отказ банка
  tok_insufficient_funds     → недостаточно средств
  tok_timeout                → провайдер не отвечает (проверка обработки таймаута)"""
import asyncio
import uuid
from dataclasses import dataclass
from decimal import Decimal

TEST_TOKENS = ["tok_visa", "tok_mastercard", "tok_declined", "tok_insufficient_funds", "tok_timeout"]


@dataclass
class ProviderResult:
    ok: bool
    reference: str | None = None
    reason: str | None = None


class FakeProvider:
    def __init__(self, latency_ms: int, max_amount: Decimal):
        self.latency = latency_ms / 1000
        self.max_amount = max_amount

    async def charge(self, token: str, amount: Decimal, currency: str) -> ProviderResult:
        await asyncio.sleep(self.latency)
        if token == "tok_timeout":
            await asyncio.sleep(3600)                      # «завис»; вызывающий код прервёт по таймауту
        if amount > self.max_amount:
            return ProviderResult(False, reason="amount_limit_exceeded")
        if token == "tok_declined":
            return ProviderResult(False, reason="card_declined")
        if token == "tok_insufficient_funds":
            return ProviderResult(False, reason="insufficient_funds")
        return ProviderResult(True, reference="ch_" + uuid.uuid4().hex[:20])
