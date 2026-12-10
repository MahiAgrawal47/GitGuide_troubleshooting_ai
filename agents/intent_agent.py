"""Intent classification agent for GitGuide."""

from __future__ import annotations

import logging
from pathlib import Path

from agents.llm_utils import generate_content_with_retry

logger: logging.Logger = logging.getLogger(__name__)

_VALID_INTENTS: frozenset[str] = frozenset({"GENERAL", "RAG", "IMAGE", "WEB_SEARCH"})

_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "intent_prompt.txt"
_CLASSIFICATION_PROMPT: str = _PROMPT_PATH.read_text(encoding="utf-8")

_LIVE_WEB_MARKERS: tuple[str, ...] = (
    "latest",
    "newest",
    "release notes",
    "outage",
    "status page",
    "today",
    "what's new",
    "recent update",
)

_OBVIOUS_GIT_ERROR_MARKERS: tuple[str, ...] = (
    "fatal:",
    "error:",
    "conflict (",
    "permission denied (publickey)",
    "non-fast-forward",
    "src refspec",
    "unrelated histories",
    "detached head",
    "rpc failed",
)


def classify_intent(user_query: str, has_image: bool) -> str:
    """Classify the user request into a GitGuide routing intent.

    Skips an LLM roundtrip when an image is uploaded or when the query contains
    an unmistakable Git CLI error signature (and does not request live news),
    falling back to Gemini classification for all other queries.
    """
    if has_image:
        logger.debug("Image present — returning IMAGE intent without LLM call.")
        return "IMAGE"

    cleaned_query = (user_query or "").strip()
    if not cleaned_query:
        raise ValueError("User query must not be empty.")

    lower_q = cleaned_query.lower()
    if not any(m in lower_q for m in _LIVE_WEB_MARKERS) and any(
        err in lower_q for err in _OBVIOUS_GIT_ERROR_MARKERS
    ):
        logger.info("Fast-path Git error signature detected — routing directly to RAG.")
        return "RAG"

    prompt = _CLASSIFICATION_PROMPT.format(query=cleaned_query)

    try:
        raw = generate_content_with_retry(prompt).upper()
        intent = raw.split()[0].strip(".,:;!") if raw else ""

        if intent not in _VALID_INTENTS:
            logger.warning("Unexpected intent '%s' from model — defaulting to RAG.", raw)
            return "RAG"

        logger.debug("Intent classified: %s", intent)
        return intent

    except Exception as exc:  # noqa: BLE001
        logger.error("Intent classification failed: %s — defaulting to RAG.", exc)
        return "RAG"
