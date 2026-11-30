from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки процесса. Адреса базы и брокера задаёт окружение."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    celery_broker_url: str
    deribit_base_url: str = "https://www.deribit.com/api/v2"
    deribit_timeout_seconds: float = 10.0
