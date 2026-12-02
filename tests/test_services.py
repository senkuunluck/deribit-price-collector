from datetime import date
from decimal import Decimal

import pytest

from app.services import PriceCollector, PriceService


class FakePrice:
    def __init__(self, ticker: str, price: Decimal, timestamp: int) -> None:
        self.ticker = ticker
        self.price = price
        self.timestamp = timestamp


class FakeRepository:
    def __init__(self) -> None:
        self.saved: list[FakePrice] = []

    async def add(self, ticker: str, price: Decimal, timestamp: int) -> FakePrice:
        record = FakePrice(ticker, price, timestamp)
        self.saved.append(record)
        return record

    async def all_for_ticker(self, ticker: str) -> list[FakePrice]:
        return [item for item in self.saved if item.ticker == ticker]

    async def latest_for_ticker(self, ticker: str) -> FakePrice | None:
        items = await self.all_for_ticker(ticker)
        return max(items, key=lambda item: item.timestamp, default=None)

    async def for_date(self, ticker: str, _: date) -> list[FakePrice]:
        return await self.all_for_ticker(ticker)


class FakeDeribitClient:
    async def get_index_price(self, ticker: str) -> Decimal:
        assert ticker == "btc_usd"
        return Decimal("65000.12")


@pytest.mark.asyncio
async def test_collector_saves_deribit_price() -> None:
    repository = FakeRepository()
    result = await PriceCollector(FakeDeribitClient(), repository).collect("BTC_USD")

    assert result.ticker == "btc_usd"
    assert result.price == Decimal("65000.12")
    assert len(repository.saved) == 1


@pytest.mark.asyncio
async def test_service_returns_latest_price() -> None:
    repository = FakeRepository()
    await repository.add("eth_usd", Decimal("2000"), 1)
    latest = await repository.add("eth_usd", Decimal("2100"), 2)

    assert await PriceService(repository).latest_price("ETH_USD") is latest


def test_service_rejects_unsupported_ticker() -> None:
    with pytest.raises(ValueError, match="Unsupported ticker"):
        PriceService.validate_ticker("sol_usd")

