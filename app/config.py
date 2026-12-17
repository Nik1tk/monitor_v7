"""Конфигурация приложения через переменные окружения."""

import os
from functools import lru_cache


class Settings:
    def __init__(self) -> None:
        self.database_url: str = os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://monitor:monitor@localhost:5432/monitoring",
        )
        self.scrape_interval: int = int(os.getenv("SCRAPE_INTERVAL", "15"))
        self.retention_days: int = int(os.getenv("RETENTION_DAYS", "30"))
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO")
        self.model_dir: str = os.getenv("MODEL_DIR", "models")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
