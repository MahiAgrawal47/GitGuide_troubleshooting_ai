"""Corrective RAG (CRAG) query rewriting agent for GitGuide."""

from __future__ import annotations

import logging
from pathlib import Path

from agents.llm_utils import generate_content_with_retry

logger: logging.Logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "crag_prompt.txt"
_REWRITE_PROMPT: str = _PROMPT_PATH.read_text(encoding="utf-8")


def rewrite_query(query: str) -> str:
    """Rewrite a Git/GitHub query to improve FAISS retrieval performance."""
    prompt = _REWRITE_PROMPT.format(query=query)

    try:
        rewritten = generate_content_with_retry(prompt)
        if not rewritten:
            logger.warning("Empty rewrite returned — keeping original query.")
            return query

        logger.info("Query rewritten: '%s' -> '%s'", query, rewritten)
        return rewritten

    except Exception as exc:  # noqa: BLE001
        logger.error("Query rewrite failed: %s — returning original query.", exc)
        return query
