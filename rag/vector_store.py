"""FAISS vector store creation, validation, safe replacement, and loading."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

logger: logging.Logger = logging.getLogger(__name__)

_REQUIRED_INDEX_FILES = ("index.faiss", "index.pkl")


def validate_vector_store_dir(index_dir: Path) -> None:
    """Verify that a saved FAISS index directory exists and contains required files."""
    if not index_dir.exists() or not index_dir.is_dir():
        raise FileNotFoundError(
            f"FAISS index directory not found at '{index_dir}'. "
            "Run 'python -m rag.indexer' or 'python scripts/build_knowledge_base.py --index' first."
        )
    missing = [name for name in _REQUIRED_INDEX_FILES if not (index_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"FAISS index at '{index_dir}' is incomplete or corrupted (missing: {', '.join(missing)}). "
            "Rebuild the index with 'python -m rag.indexer'."
        )


def create_vector_store(
    documents: list[Document],
    embeddings: Embeddings,
    save_path: Path,
) -> FAISS:
    """Create a FAISS vector store, verify it in a staging dir, and persist atomically.

    Existing index files at ``save_path`` are preserved until the new index has
    been successfully built, saved, and verified to load cleanly.
    """
    if not documents:
        raise ValueError("Cannot build a FAISS vector store from zero document chunks.")

    logger.info("Creating FAISS vector store from %d chunks.", len(documents))
    save_path.parent.mkdir(parents=True, exist_ok=True)
    staging_path = save_path.parent / f".{save_path.name}_staging"
    backup_path = save_path.parent / f".{save_path.name}_backup"

    try:
        if staging_path.exists():
            shutil.rmtree(staging_path)
        staging_path.mkdir(parents=True, exist_ok=True)

        vector_store = FAISS.from_documents(documents, embeddings)
        vector_store.save_local(str(staging_path))

        # Verify the staged index is complete and readable before swapping
        load_vector_store(staging_path, embeddings)

        if backup_path.exists():
            shutil.rmtree(backup_path)

        had_existing = save_path.exists()
        if had_existing:
            save_path.rename(backup_path)

        try:
            staging_path.rename(save_path)
        except Exception:
            if had_existing and backup_path.exists() and not save_path.exists():
                backup_path.rename(save_path)
            raise

        if backup_path.exists():
            shutil.rmtree(backup_path, ignore_errors=True)

        logger.info("Saved and verified FAISS index at '%s'.", save_path)
        return vector_store
    except Exception as exc:  # noqa: BLE001
        if staging_path.exists():
            shutil.rmtree(staging_path, ignore_errors=True)
        logger.error("Failed to create/save FAISS vector store: %s", exc)
        raise RuntimeError(f"FAISS indexing failed: {exc}") from exc


def load_vector_store(
    load_path: Path,
    embeddings: Embeddings,
) -> FAISS:
    """Load and validate a FAISS vector store from disk."""
    validate_vector_store_dir(load_path)
    logger.info("Loading FAISS index from '%s'.", load_path)
    try:
        return FAISS.load_local(
            str(load_path),
            embeddings,
            allow_dangerous_deserialization=True,
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to load FAISS index from '%s': %s", load_path, exc)
        raise RuntimeError(f"Corrupted or unreadable FAISS index at '{load_path}': {exc}") from exc
