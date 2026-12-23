"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

# Default data directory sits at the project root: <project_root>/data
BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"


class Settings(BaseSettings):
    """Runtime settings for the AI Incident Intelligence Platform backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI Incident Intelligence Platform"
    APP_VERSION: str = "2.0.0"
    API_PREFIX: str = "/api"
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    DEBUG: bool = True

    # File-backed storage directory (single source of truth)
    DATA_DIR: str = str(DEFAULT_DATA_DIR)

    # External AI Agent placeholder integration settings
    AI_AGENT_URL: str = "http://localhost:8001/analyze"
    AI_AGENT_TIMEOUT_SECONDS: int = 15
    ENABLE_MOCK_FALLBACK: bool = True

    # Upload settings
    MAX_UPLOAD_SIZE_MB: int = 10
    ALLOWED_LOG_EXTENSIONS: List[str] = [".log", ".txt", ".json", ".csv"]

    # CORS settings
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def data_path(self) -> Path:
        return Path(self.DATA_DIR).resolve()

    @property
    def uploaded_logs_path(self) -> Path:
        return self.data_path / "uploaded_logs"

    @property
    def reports_path(self) -> Path:
        return self.data_path / "reports"

    @property
    def incidents_file_path(self) -> Path:
        return self.data_path / "incidents.json"

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
