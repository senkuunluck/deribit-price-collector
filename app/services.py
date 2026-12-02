from datetime import date
from decimal import Decimal
from time import time

from app.deribit import DeribitClient
from app.models import Price
from app.repositories import PriceRepository


class PriceService:
    supported_tickers = frozenset({"btc_usd", "eth_usd"})

    def __init__(self, repository: PriceRepository) -> None:
        self._repository = repository

    @classmethod
    def validate_ticker(cls, ticker: str) -> str:
        normalized = ticker.lower()
        if normalized not in cls.supported_tickers:
            supported = ", ".join(sorted(cls.supported_tickers))
            raise ValueError(f"Unsupported ticker '{ticker}'. Supported tickers: {supported}")
        return normalized

    async def all_prices(self, ticker: str) -> list[Price]:
        return await self._repository.all_for_ticker(self.validate_ticker(ticker))

    async def latest_price(self, ticker: str) -> Price | None:
        return await self._repository.latest_for_ticker(self.validate_ticker(ticker))

    async def prices_for_date(self, ticker: str, requested_date: date) -> list[Price]:
        return await self._repository.for_date(self.validate_ticker(ticker), requested_date)


class PriceCollector:
    def __init__(self, client: DeribitClient, repository: PriceRepository) -> None:
        self._client = client
        self._repository = repository

    async def collect(self, ticker: str) -> Price:
        normalized = PriceService.validate_ticker(ticker)
        price: Decimal = await self._client.get_index_price(normalized)
        return await self._repository.add(normalized, price, int(time()))

