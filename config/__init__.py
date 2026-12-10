"""Configuration package for GitGuide – Git & GitHub Troubleshooting AI."""

from config.settings import (
    DEFAULT_EMBEDDING_MODEL,
    DEFAULT_GEMINI_MODEL,
    RAGConfig,
    Settings,
    get_rag_config,
    get_settings,
    validate_environment,
)

__all__ = [
    "DEFAULT_EMBEDDING_MODEL",
    "DEFAULT_GEMINI_MODEL",
    "RAGConfig",
    "Settings",
    "get_rag_config",
    "get_settings",
    "validate_environment",
]
