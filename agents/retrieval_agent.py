"""Retrieval agent for GitGuide.

Loads and caches the persisted FAISS vector store once per process (and shares
the cached instance with Streamlit's ``@st.cache_resource``) so Sentence
Transformers and FAISS are never reloaded per query.
"""

from __future__ import annotations

import logging
from pathlib import Path

from config.settings import get_rag_config
from rag.embeddings import get_embeddings_model
from rag.retriever import retrieve_with_metadata
from rag.vector_store import load_vector_store

logger: logging.Logger = logging.getLogger(__name__)

_vector_store = None


def reset_vector_store_cache() -> None:
    """Clear the cached FAISS vector store instance (useful for tests/rebuilds)."""
    global _vector_store
    _vector_store = None


def set_vector_store_cache(vector_store) -> None:
    """Inject a preloaded FAISS vector store (e.g. from Streamlit @st.cache_resource)."""
    global _vector_store
    _vector_store = vector_store


def get_vector_store():
    """Load and cache the persisted FAISS vector store without rebuilding it."""
    global _vector_store
    if _vector_store is not None:
        return _vector_store

    cfg = get_rag_config()
    index_path: Path = cfg.faiss_index_dir
    embeddings = get_embeddings_model()
    _vector_store = load_vector_store(index_path, embeddings)
    logger.info("FAISS vector store loaded from '%s'.", index_path)
    return _vector_store


def retrieve_documents_with_sources(
    query: str,
    top_k: int = 5,
) -> tuple[list[str], str, list[dict[str, str]]]:
    """Retrieve relevant chunks, formatted context, and citation metadata from FAISS."""
    vector_store = get_vector_store()
    doc_strings, context, sources = retrieve_with_metadata(
        query=query,
        top_k=top_k,
        vector_store=vector_store,
    )
    logger.info("Retrieved %d document chunks from GitGuide FAISS index.", len(doc_strings))
    return doc_strings, context, sources


def retrieve_documents(query: str, top_k: int = 5) -> tuple[list[str], str]:
    """Retrieve relevant documents from the GitGuide knowledge base."""
    doc_strings, context, _ = retrieve_documents_with_sources(query=query, top_k=top_k)
    return doc_strings, context
