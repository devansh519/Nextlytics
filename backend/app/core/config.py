from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # -----------------------------------------
    # Application
    # -----------------------------------------

    app_name: str = "Nextlytics"
    app_env: str = "development"
    debug: bool = True
    api_prefix: str = "/api/v1"

    # -----------------------------------------
    # LLM
    # -----------------------------------------

    llm_provider: str = "groq"
    llm_model: str = "openai/gpt-oss-20b"

    groq_api_key: str

    # -----------------------------------------
    # Storage
    # -----------------------------------------

    upload_dir: str = "storage/datasets"

    # -----------------------------------------
    # Environment configuration
    # -----------------------------------------

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()