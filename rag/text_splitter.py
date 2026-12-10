"""Markdown-aware text splitting using RecursiveCharacterTextSplitter."""

from __future__ import annotations

import logging

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger: logging.Logger = logging.getLogger(__name__)

_MARKDOWN_SEPARATORS: list[str] = [
    "\n## ",
    "\n### ",
    "\n#### ",
    "\n```",
    "\n\n",
    "\n",
    " ",
    "",
]


def split_documents(
    documents: list[Document],
    chunk_size: int = 1200,
    chunk_overlap: int = 200,
) -> list[Document]:
    """Split documents into semantically meaningful chunks without fracturing code blocks.

    Args:
        documents: List of loaded Document objects.
        chunk_size: Maximum character size of each chunk.
        chunk_overlap: Character overlap between consecutive chunks.

    Returns:
        A list of non-empty chunked Document objects with preserved metadata.
    """
    if not documents:
        logger.warning("split_documents received an empty document list.")
        return []

    logger.info("Splitting %d documents (chunk_size=%d, overlap=%d).", len(documents), chunk_size, chunk_overlap)

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=_MARKDOWN_SEPARATORS,
        keep_separator=True,
    )

    raw_chunks = text_splitter.split_documents(documents)
    chunks: list[Document] = []
    for idx, chunk in enumerate(raw_chunks):
        cleaned = chunk.page_content.strip()
        if not cleaned:
            continue
        chunk.page_content = cleaned
        chunk.metadata = {**chunk.metadata, "chunk_index": idx}
        chunks.append(chunk)

    logger.info("Created %d non-empty chunks.", len(chunks))
    return chunks
