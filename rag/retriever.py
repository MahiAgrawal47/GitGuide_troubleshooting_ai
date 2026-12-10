"""Retriever wrapper for querying the FAISS vector store with metadata."""

from __future__ import annotations

import logging
from typing import Any

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from config.settings import get_rag_config
from rag.embeddings import get_embeddings_model
from rag.vector_store import load_vector_store

logger: logging.Logger = logging.getLogger(__name__)


def format_retrieved_chunks(docs: list[Document]) -> tuple[list[str], str, list[dict[str, str]]]:
    """Format retrieved LangChain Documents into chunk texts, labelled context, and source metadata."""
    chunk_texts: list[str] = []
    formatted_sections: list[str] = []
    sources: list[dict[str, str]] = []
    seen_sources: set[tuple[str, str]] = set()

    for idx, doc in enumerate(docs, start=1):
        meta: dict[str, Any] = doc.metadata or {}
        title = str(meta.get("title") or meta.get("source") or f"Document {idx}")
        url = str(meta.get("source_url") or "")
        category = str(meta.get("category") or "general")
        file_ref = str(meta.get("source") or "")

        header_parts = [f"Source {idx}: {title}", f"Category: {category}"]
        if url:
            header_parts.append(f"URL: {url}")
        elif file_ref:
            header_parts.append(f"File: {file_ref}")

        chunk_text = doc.page_content.strip()
        chunk_texts.append(chunk_text)
        formatted_sections.append(f"[{' | '.join(header_parts)}]\n{chunk_text}")

        source_key = (title, url or file_ref)
        if source_key not in seen_sources:
            seen_sources.add(source_key)
            sources.append(
                {
                    "title": title,
                    "url": url,
                    "category": category,
                    "file": file_ref,
                    "source_type": "local_kb",
                }
            )

    return chunk_texts, "\n\n---\n\n".join(formatted_sections), sources


def retrieve_with_metadata(
    query: str,
    top_k: int = 5,
    vector_store: FAISS | None = None,
) -> tuple[list[str], str, list[dict[str, str]]]:
    """Retrieve top-k documents from FAISS along with formatted context and citation metadata."""
    if not query or not query.strip():
        raise ValueError("Retrieval query must not be empty.")

    store = vector_store
    if store is None:
        cfg = get_rag_config()
        embeddings = get_embeddings_model()
        store = load_vector_store(cfg.faiss_index_dir, embeddings)

    retriever = store.as_retriever(search_kwargs={"k": top_k})
    docs = retriever.invoke(query)
    logger.info("Retrieved %d document chunks from FAISS for query.", len(docs))
    return format_retrieved_chunks(docs)


def retrieve_documents(
    query: str,
    top_k: int = 5,
    vector_store: FAISS | None = None,
) -> tuple[list[str], str]:
    """Retrieve relevant documents from the FAISS index."""
    chunk_texts, context, _ = retrieve_with_metadata(
        query=query,
        top_k=top_k,
        vector_store=vector_store,
    )
    return chunk_texts, context
