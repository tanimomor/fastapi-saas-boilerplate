"""All settings, read once from the environment (and .env in local development)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "FastAPI Boilerplate"
    environment: str = "local"  # local | test | staging | production
    debug: bool = False
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = []

    # Modules loaded at start: modules/<name>/module.py
    installed_modules: list[str] = ["orders", "ai"]

    # Database
    database_url: str = "postgresql+asyncpg://app:app@localhost:5432/app"
    db_pool_size: int = 10

    # Redis, Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    rate_limit_per_minute: int = 300

    # Auth service: tokens are verified here with its public key, no call per request
    auth_public_key: str = ""
    auth_algorithms: list[str] = ["RS256"]
    auth_issuer: str | None = None
    auth_audience: str | None = None
    auth_service_url: str = "http://auth:8000"
    permission_cache_seconds: int = 300

    # Real time (Socket.IO). With Redis, several workers can broadcast to each other.
    realtime_use_redis: bool = True

    # Monitoring
    sentry_dsn: str | None = None
    sentry_traces_sample_rate: float = 0.1

    # Integrations
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    mail_from: str = "no-reply@example.com"
    sms_api_url: str | None = None
    sms_api_key: str | None = None
    storage_dir: str = "var/uploads"

    # AI
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = ""
    embedding_model: str = ""
    embedding_dimensions: int = 1536
    langfuse_public_key: str | None = None
    langfuse_secret_key: str | None = None
    langfuse_host: str | None = None

    @property
    def is_test(self) -> bool:
        return self.environment == "test"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
