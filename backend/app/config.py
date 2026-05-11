from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env",),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # PostgreSQL
    database_url: str = "postgresql+asyncpg://semantic:change_me@localhost:5432/semantic"

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "semantic_search_chunks"

    # Embeddings
    embedding_mode: str = "openai"
    local_model_name: str = "paraphrase-multilingual-MiniLM-L12-v2"
    embedding_openai_model: str = "text-embedding-3-small"
    openai_api_key: Optional[str] = None

    # Files
    upload_dir: str = "./data/uploads"
    max_file_mb: int = 50

    # CORS (comma-separated in env)
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:5173"


@lru_cache
def get_settings() -> Settings:
    return Settings()
