"""Ingestion and Indexing pipeline executor for GitGuide (local HuggingFace embeddings)."""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone

from config.settings import get_rag_config
from rag.document_loader import load_documents_from_directory
from rag.embeddings import get_embeddings_model
from rag.text_splitter import split_documents
from rag.vector_store import create_vector_store

logger: logging.Logger = logging.getLogger(__name__)


def run_indexing_pipeline() -> dict[str, object]:
    """Run the full document ingestion and local FAISS indexing pipeline.

    Uses local HuggingFace embeddings (no external API calls).
    """
    start_time = time.perf_counter()
    cfg = get_rag_config()
    logger.info("Starting GitGuide local RAG indexing pipeline from '%s'.", cfg.knowledge_base_dir)

    documents = load_documents_from_directory(cfg.knowledge_base_dir)
    if not documents:
        raise RuntimeError(
            f"No valid documents found in '{cfg.knowledge_base_dir}'. "
            "Run 'python scripts/collect_knowledge_base.py' before building the FAISS index."
        )

    chunks = split_documents(documents)
    if not chunks:
        raise RuntimeError("Document splitting produced zero chunks. Aborting FAISS index build.")

    embeddings_model = get_embeddings_model()
    create_vector_store(chunks, embeddings_model, cfg.faiss_index_dir)

    elapsed_seconds = round(time.perf_counter() - start_time, 2)
    metadata = {
        "indexed_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_seconds,
        "knowledge_base_dir": str(cfg.knowledge_base_dir),
        "faiss_index_dir": str(cfg.faiss_index_dir),
        "embedding_provider": "huggingface_local",
        "embedding_model": cfg.embedding_model,
        "document_count": len(documents),
        "chunk_count": len(chunks),
    }
    (cfg.faiss_index_dir / "index_metadata.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    logger.info(
        "GitGuide RAG indexing pipeline completed in %.2fs: %d docs -> %d chunks.",
        elapsed_seconds,
        len(documents),
        len(chunks),
    )
    return metadata


if __name__ == "__main__":
    summary = run_indexing_pipeline()
    print(json.dumps(summary, indent=2))
