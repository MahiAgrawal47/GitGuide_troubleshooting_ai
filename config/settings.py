"""Centralised application configuration for GitGuide.

Loads environment variables from a ``.env`` file once at import time and
exposes runtime settings through frozen, cached dataclasses.

All other modules must import from this module instead of reading
``os.environ`` directly.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

_PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env", override=False)

logger: logging.Logger = logging.getLogger(__name__)

DEFAULT_GEMINI_MODEL: str = "gemini-3.5-flash-lite"
DEFAULT_EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"


def _require_env(key: str) -> str:
    """Read a required environment variable."""
    value: str | None = os.getenv(key)
    if not value or not value.strip():
        raise ValueError(
            f"Required environment variable '{key}' is not set. "
            "Copy .env.example to .env and add your API key."
        )
    return value.strip()


def validate_environment() -> list[str]:
    """Return a list of missing required environment variable names."""
    required = ("GEMINI_API_KEY", "TAVILY_API_KEY")
    return [key for key in required if not (os.getenv(key) or "").strip()]


def _configure_logging(level: str) -> None:
    """Configure the root logger with a structured format."""
    numeric_level: int = getattr(logging, level.upper(), logging.INFO)
    root: logging.Logger = logging.getLogger()

    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        root.addHandler(handler)

    root.setLevel(numeric_level)


@dataclass(frozen=True)
class RAGConfig:
    """Offline-safe configuration for local embeddings, knowledge base, and FAISS."""

    embedding_model: str
    log_level: str
    project_root: Path = field(default_factory=lambda: _PROJECT_ROOT)
    knowledge_base_dir: Path = field(
        default_factory=lambda: _PROJECT_ROOT / "knowledge_base"
    )
    faiss_index_dir: Path = field(
        default_factory=lambda: _PROJECT_ROOT / "faiss_index"
    )


@lru_cache(maxsize=1)
def get_rag_config() -> RAGConfig:
    """Return local RAG configuration without requiring external API keys."""
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
    _configure_logging(log_level)
    embedding_model = (
        os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip()
        or DEFAULT_EMBEDDING_MODEL
    )
    return RAGConfig(
        embedding_model=embedding_model,
        log_level=log_level,
    )


@dataclass(frozen=True)
class Settings:
    """Immutable full application configuration including LLM and Tavily keys."""

    gemini_api_key: str
    tavily_api_key: str
    log_level: str

    gemini_model: str
    embedding_model: str

    project_root: Path = field(default_factory=lambda: _PROJECT_ROOT)

    knowledge_base_dir: Path = field(
        default_factory=lambda: _PROJECT_ROOT / "knowledge_base"
    )

    faiss_index_dir: Path = field(
        default_factory=lambda: _PROJECT_ROOT / "faiss_index"
    )

    uploads_dir: Path = field(
        default_factory=lambda: _PROJECT_ROOT / "uploads" / "images"
    )

    def ensure_runtime_dirs(self) -> None:
        """Create runtime directories if they do not already exist."""
        for directory in (
            self.faiss_index_dir,
            self.uploads_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the application Settings singleton."""
    rag_cfg = get_rag_config()

    settings = Settings(
        gemini_api_key=_require_env("GEMINI_API_KEY"),
        tavily_api_key=_require_env("TAVILY_API_KEY"),
        gemini_model=os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL,
        embedding_model=rag_cfg.embedding_model,
        log_level=rag_cfg.log_level,
    )

    settings.ensure_runtime_dirs()
    return settings
