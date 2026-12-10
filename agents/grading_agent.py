"""Retrieval grading agent for GitGuide."""

from __future__ import annotations

import logging
from pathlib import Path

from agents.llm_utils import generate_content_with_retry

logger: logging.Logger = logging.getLogger(__name__)

_VALID_GRADES: frozenset[str] = frozenset({"GOOD", "BAD"})

_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "grading_prompt.txt"
_GRADING_PROMPT: str = _PROMPT_PATH.read_text(encoding="utf-8")


def grade_retrieval(query: str, context: str) -> str:
    """Grade the quality of retrieved context against the user query."""
    if not context or not context.strip():
        logger.info("Empty retrieval context — grading as BAD without LLM call.")
        return "BAD"

    prompt = _GRADING_PROMPT.format(query=query, context=context)

    try:
        raw = generate_content_with_retry(prompt).upper()
        grade = raw.split()[0].strip(".,:;!") if raw else ""

        if grade not in _VALID_GRADES:
            logger.warning("Unexpected grade '%s' from model — defaulting to BAD.", raw)
            return "BAD"

        logger.info("Retrieval grade: %s", grade)
        return grade

    except Exception as exc:  # noqa: BLE001
        logger.error("Grading failed: %s — defaulting to BAD.", exc)
        return "BAD"
