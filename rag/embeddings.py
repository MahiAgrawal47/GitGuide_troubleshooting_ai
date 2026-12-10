"""Local HuggingFace Sentence Transformers embedding provider for GitGuide.

Uses ``sentence-transformers/all-MiniLM-L6-v2`` via ``HuggingFaceEmbeddings``
for both document indexing and query embedding, requiring zero external API
calls or paid embedding quotas. Prefers ``local_files_only=True`` when the model
is already cached locally to avoid HuggingFace Hub network roundtrips on startup.
"""

from __future__ import annotations

import logging
from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings

from config.settings import get_rag_config

logger: logging.Logger = logging.getLogger(__name__)


def _build_hf_embeddings(model_name: str, local_files_only: bool) -> HuggingFaceEmbeddings:
    """Construct a HuggingFaceEmbeddings instance with normalized CPU vectors."""
    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={"device": "cpu", "local_files_only": local_files_only},
        encode_kwargs={"normalize_embeddings": True},
    )


@lru_cache(maxsize=1)
def _load_cached_embeddings(model_name: str) -> HuggingFaceEmbeddings:
    """Load and cache the local HuggingFace embedding model.

    Attempts offline-first loading (``local_files_only=True``) so cached models
    load without network latency. Falls back to remote download only if the
    local cache is missing.
    """
    logger.info("Initializing local HuggingFace embedding model (local_files_only=True): %s", model_name)
    try:
        return _build_hf_embeddings(model_name, local_files_only=True)
    except Exception as local_exc:  # noqa: BLE001
        logger.info(
            "Local cache miss or offline load failed for '%s' (%s); attempting download (local_files_only=False).",
            model_name,
            local_exc,
        )
        try:
            return _build_hf_embeddings(model_name, local_files_only=False)
        except Exception as remote_exc:  # noqa: BLE001
            logger.error("Failed to load embedding model '%s': %s", model_name, remote_exc)
            raise RuntimeError(
                f"Unable to initialize local embedding model '{model_name}': {remote_exc}. "
                "Ensure 'sentence-transformers' is installed and the model is cached locally "
                "or accessible from HuggingFace Hub."
            ) from remote_exc


def get_embeddings_model() -> HuggingFaceEmbeddings:
    """Return the shared local HuggingFaceEmbeddings instance."""
    cfg = get_rag_config()
    return _load_cached_embeddings(cfg.embedding_model)


def clear_embeddings_cache() -> None:
    """Clear the cached embedding model instance (primarily for testing)."""
    _load_cached_embeddings.cache_clear()
