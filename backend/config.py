"""Central configuration loaded from environment variables."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ── API keys (all optional — system degrades gracefully) ──
    OPENAI_API_KEY: str = ""
    NOTION_API_KEY: str = ""
    GITHUB_TOKEN: str = ""
    SLACK_BOT_TOKEN: str = ""

    # ── Models ──
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    LLM_MODEL: str = "gpt-4o-mini"

    # ── Vector store ──
    CHROMA_PATH: str = "./data/chroma"
    COLLECTION_NAME: str = "company_brain"

    # ── Pipeline ──
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K: int = 5
    GAP_THRESHOLD: int = 40          # confidence % below which a query is a knowledge gap

    # ── Files ──
    GAPS_FILE: str = "./data/gaps.json"

    # ── Server ──
    CORS_ORIGINS: str = "*"


settings = Settings()
