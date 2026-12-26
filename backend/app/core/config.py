"""Environment-based settings. No secrets are hard-coded."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "OpsPilot"
    environment: str = "development"
    database_url: str = "postgresql+psycopg://opspilot:change-me@localhost:5432/opspilot"
    qdrant_url: str = "http://localhost:6333"
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "llama3.2:3b"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    max_verification_retries: int = 2
    approval_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
