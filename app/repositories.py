from datetime import UTC, date, datetime, time
from decimal import Decimal

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Price


class PriceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, ticker: str, price: Decimal, timestamp: int) -> Price:
        record = Price(ticker=ticker, price=price, timestamp=timestamp)
        self._session.add(record)
        await self._session.commit()
        await self._session.refresh(record)
        return record

    async def all_for_ticker(self, ticker: str) -> list[Price]:
        return list((await self._session.scalars(self._by_ticker(ticker))).all())

    async def latest_for_ticker(self, ticker: str) -> Price | None:
        statement = self._by_ticker(ticker).order_by(Price.timestamp.desc()).limit(1)
        return (await self._session.scalars(statement)).first()

    async def for_date(self, ticker: str, requested_date: date) -> list[Price]:
        start = int(datetime.combine(requested_date, time.min, UTC).timestamp())
        end = int(datetime.combine(requested_date, time.max, UTC).timestamp())
        statement = self._by_ticker(ticker).where(Price.timestamp.between(start, end))
        return list((await self._session.scalars(statement)).all())

    @staticmethod
    def _by_ticker(ticker: str) -> Select[tuple[Price]]:
        return select(Price).where(Price.ticker == ticker).order_by(Price.timestamp.asc())

