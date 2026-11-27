"""SAFER application configuration loaded from environment variables."""

from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings populated from .env / environment."""

    # ── Database ───────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/safer"

    # ── MinIO / Object Storage ─────────────────────────────────────────
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "safer-evidence"
    MINIO_USE_SSL: bool = False

    # ── Authentication / JWT ───────────────────────────────────────────
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # ── Encryption ─────────────────────────────────────────────────────
    ENCRYPTION_KEY: str = "0" * 64  # hex-encoded 32 bytes – override in .env

    # ── AI / Search ────────────────────────────────────────────────────
    FAISS_INDEX_PATH: str = "./data/faiss_index"
    MODEL_PATH: str = "./data/models"

    # ── Uploads ────────────────────────────────────────────────────────
    UPLOAD_DIR: str = "./data/uploads"
    MAX_UPLOAD_SIZE: int = 500 * 1024 * 1024  # 500 MB

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
