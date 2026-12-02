from dataclasses import dataclass
from os import getenv


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    celery_broker_url: str
    deribit_base_url: str

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            database_url=getenv(
                "DATABASE_URL", "postgresql+asyncpg://prices:prices@localhost:5432/prices"
            ),
            celery_broker_url=getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
            deribit_base_url=getenv("DERIBIT_BASE_URL", "https://www.deribit.com/api/v2"),
        )

