"""RAG package for GitGuide – Git & GitHub Troubleshooting AI."""

from rag.document_loader import load_documents_from_directory, normalize_text
from rag.embeddings import clear_embeddings_cache, get_embeddings_model
from rag.indexer import run_indexing_pipeline
from rag.retriever import retrieve_documents, retrieve_with_metadata
from rag.text_splitter import split_documents
from rag.vector_store import (
    create_vector_store,
    load_vector_store,
    validate_vector_store_dir,
)

__all__ = [
    "clear_embeddings_cache",
    "get_embeddings_model",
    "run_indexing_pipeline",
    "load_documents_from_directory",
    "normalize_text",
    "retrieve_documents",
    "retrieve_with_metadata",
    "split_documents",
    "create_vector_store",
    "load_vector_store",
    "validate_vector_store_dir",
]
