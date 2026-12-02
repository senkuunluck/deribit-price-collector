from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.database import create_database, session_dependency
from app.models import Base
from app.repositories import PriceRepository
from app.schemas import PriceResponse
from app.services import PriceService


def create_app() -> FastAPI:
    settings = Settings.from_environment()
    database = create_database(settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with database.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        yield
        await database.engine.dispose()

    app = FastAPI(title="Deribit price API", lifespan=lifespan)

    def get_session() -> AsyncIterator[AsyncSession]:
        return session_dependency(database.sessions)

    def get_service(session: AsyncSession = Depends(get_session)) -> PriceService:
        return PriceService(PriceRepository(session))

    def checked_ticker(ticker: str = Query(..., min_length=1)) -> str:
        try:
            return PriceService.validate_ticker(ticker)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    @app.get("/prices", response_model=list[PriceResponse])
    async def get_prices(
        ticker: str = Depends(checked_ticker), service: PriceService = Depends(get_service)
    ) -> list[PriceResponse]:
        return await service.all_prices(ticker)

    @app.get("/prices/latest", response_model=PriceResponse)
    async def get_latest_price(
        ticker: str = Depends(checked_ticker), service: PriceService = Depends(get_service)
    ) -> PriceResponse:
        price = await service.latest_price(ticker)
        if price is None:
            raise HTTPException(status_code=404, detail="No prices collected for this ticker yet")
        return price

    @app.get("/prices/by-date", response_model=list[PriceResponse])
    async def get_prices_by_date(
        requested_date: date,
        ticker: str = Depends(checked_ticker),
        service: PriceService = Depends(get_service),
    ) -> list[PriceResponse]:
        return await service.prices_for_date(ticker, requested_date)

    return app

