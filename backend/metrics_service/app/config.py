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
    JWT_EXPIRE_MINUTES: int = 60

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()
