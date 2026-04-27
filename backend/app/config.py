from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = Path(__file__).parent.parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), extra="ignore")

    # LLM — loaded from .env
    llm_provider: str = "openrouter"
    openrouter_api_key: str = ""
    openrouter_model: str = "minimax/minimax-m2.7"
    gemini_api_key: str = ""

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/credential_detector"

    # Auth
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440  # 24 h

    # CORS
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # Gerrit integration (optional — leave blank to disable)
    gerrit_url: str = ""              # e.g. https://gerrit.company.com
    gerrit_user: str = ""             # service account username
    gerrit_http_password: str = ""    # Gerrit HTTP password (Settings > HTTP credentials)
    gerrit_label: str = "Credential-Check"
    gerrit_ssl_verify: bool = True    # set False for self-signed certs


@lru_cache
def get_settings() -> Settings:
    return Settings()
