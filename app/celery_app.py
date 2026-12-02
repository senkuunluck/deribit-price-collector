import asyncio

from celery import Celery

from app.config import Settings
from app.database import create_database
from app.deribit import DeribitClient
from app.models import Base
from app.repositories import PriceRepository
from app.services import PriceCollector


def create_celery() -> Celery:
    settings = Settings.from_environment()
    application = Celery("deribit_collector", broker=settings.celery_broker_url)
    application.conf.update(
        beat_schedule={
            "collect-index-prices-every-minute": {
                "task": "app.celery_app.collect_all_prices",
                "schedule": 60.0,
            }
        },
        timezone="UTC",
    )
    return application


celery_app = create_celery()


async def _collect_all_prices() -> None:
    settings = Settings.from_environment()
    database = create_database(settings.database_url)
    async with database.engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    try:
        async with database.sessions() as session:
            collector = PriceCollector(DeribitClient(settings.deribit_base_url), PriceRepository(session))
            for ticker in ("btc_usd", "eth_usd"):
                await collector.collect(ticker)
    finally:
        await database.engine.dispose()


@celery_app.task(name="app.celery_app.collect_all_prices")
def collect_all_prices() -> None:
    asyncio.run(_collect_all_prices())

