from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Sakhie API"
    database_url: str = "postgresql+psycopg://sakhie:sakhie@127.0.0.1:5432/sakhie"
    redis_url: str = "redis://127.0.0.1:6379/0"
    voqalize_agent_id: str = ""
    voqalize_secret_key: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
