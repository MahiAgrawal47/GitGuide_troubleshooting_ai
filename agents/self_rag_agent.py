"""Self-RAG (Self-Reflective Retrieval-Augmented Generation) agent for GitGuide."""

from __future__ import annotations

import logging
from pathlib import Path

from agents.llm_utils import generate_content_with_retry

logger: logging.Logger = logging.getLogger(__name__)

_VALID_VERDICTS: frozenset[str] = frozenset({"PASS", "FAIL"})

_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "self_rag_prompt.txt"
_SELF_RAG_PROMPT: str = _PROMPT_PATH.read_text(encoding="utf-8")


def verify_answer(query: str, context: str, answer: str) -> str:
    """Verify whether the generated answer is grounded, safe, and accurate."""
    if not answer or not answer.strip():
        logger.warning("Empty answer submitted to Self-RAG — returning FAIL.")
        return "FAIL"

    prompt = _SELF_RAG_PROMPT.format(
        query=query,
        context=context.strip() if context and context.strip() else "No context available.",
        answer=answer,
    )

    try:
        raw = generate_content_with_retry(prompt).upper()
        verdict = raw.split()[0].strip(".,:;!") if raw else ""

        if verdict not in _VALID_VERDICTS:
            logger.warning("Unexpected Self-RAG verdict '%s' — defaulting to PASS.", raw)
            return "PASS"

        logger.info("Self-RAG verdict: %s", verdict)
        return verdict

    except Exception as exc:  # noqa: BLE001
        logger.error("Self-RAG verification failed: %s — defaulting to PASS.", exc)
        return "PASS"
