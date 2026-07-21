"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central runtime configuration.

    Values are read from environment variables (or a local .env file) so the
    same image can run unchanged across dev, CI and production.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "image-processing-python"
    app_version: str = "1.0.0"
    debug: bool = False

    # Networking
    host: str = "0.0.0.0"
    port: int = 8000

    # Upload limits
    max_upload_bytes: int = 25 * 1024 * 1024  # 25 MB
    allowed_input_formats: tuple[str, ...] = ("PNG", "JPEG", "WEBP", "TIFF", "BMP", "GIF")

    # Redis / Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # Rate limiting (requests per window per client)
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60

    # Background removal model
    rembg_model: str = "u2net"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()
