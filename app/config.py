from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    return int(value) if value else default


def _env_path(name: str, default: str) -> Path:
    raw_value = os.getenv(name, default)
    path = Path(raw_value)
    return path if path.is_absolute() else BASE_DIR / path


@dataclass(frozen=True, slots=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "Healthcare AI Assistant")
    environment: str = os.getenv("ENVIRONMENT", "development")
    data_dir: Path = _env_path("DATA_DIR", "data")
    vector_store_dir: Path = _env_path("VECTOR_STORE_DIR", "vector_store")
    log_file: Path = _env_path("LOG_FILE", "logs/app.log")
    chroma_collection: str = os.getenv("CHROMA_COLLECTION", "healthcare_docs")
    embedding_model_name: str = os.getenv(
        "EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"
    )
    embedding_device: str = os.getenv("EMBEDDING_DEVICE", "cpu")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "phi3:mini")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    chunk_size: int = _env_int("CHUNK_SIZE", 600)
    chunk_overlap: int = _env_int("CHUNK_OVERLAP", 100)
    top_k: int = _env_int("TOP_K", 4)


settings = Settings()
