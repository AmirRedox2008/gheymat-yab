from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./ghimat.db"
    refresh_interval_seconds: int = 60
    allow_demo_fallback: bool = True

    # با پیشوند GHIMAT_ از متغیرهای محیطی دیگر پروژه‌ها ایزوله می‌ماند
    model_config = {"env_file": ".env", "env_prefix": "GHIMAT_", "extra": "ignore"}

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_url(cls, value: object) -> object:
        """اگر DATABASE_URL با فرمت Prisma (file:...) داده شده باشد،
        به URL استاندارد SQLAlchemy تبدیل می‌شود."""
        if isinstance(value, str) and value.startswith("file:"):
            path = value[len("file:"):]
            return f"sqlite:///{path}"
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
