from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки сервиса. Значения берутся из переменных окружения (.env)."""

    model_config = SettingsConfigDict(extra="ignore")

    POSTGRES_USER: str = "slf"
    POSTGRES_PASSWORD: str = "change_me"
    POSTGRES_DB: str = "slf_db"
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432

    JWT_SECRET: str = "change_me_secret"
    JWT_ALGORITHM: str = "HS256"

    REDIS_URL: str = "redis://redis:6379/0"

    # Куда обращаться за прогнозом
    FORECAST_URL: str = "http://forecast_service:8000"
    # Как часто Celery beat проверяет все активные правила, минут
    CHECK_INTERVAL_MINUTES: int = 60
    # Параметры прогноза, который строится при проверке правила
    ALERT_HORIZON_STEPS: int = 24
    ALERT_STEP_MINUTES: int = 60

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()
