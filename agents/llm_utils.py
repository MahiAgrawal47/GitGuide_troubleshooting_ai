"""Shared Gemini LLM helper with cached client and exponential backoff on 429s."""

from __future__ import annotations

import logging
import random
import re
import time
from functools import lru_cache
from typing import Any

import google.generativeai as genai

from config.settings import get_settings

logger: logging.Logger = logging.getLogger(__name__)

_RETRY_DELAY_RE = re.compile(r"retry in (\d+(?:\.\d+)?)s", re.IGNORECASE)
_MAX_BACKOFF_SECONDS: float = 45.0


@lru_cache(maxsize=4)
def _get_generative_model(api_key: str, model_name: str) -> genai.GenerativeModel:
    """Configure and cache a Gemini GenerativeModel instance."""
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(model_name)


def clear_model_cache() -> None:
    """Clear the cached GenerativeModel client (primarily for testing)."""
    _get_generative_model.cache_clear()


def _compute_backoff_delay(error_message: str, attempt: int, base_delay: float = 2.0) -> float:
    """Compute exponential backoff with jitter, honoring server retry hints when larger."""
    exp_delay = base_delay * (2 ** attempt) + random.uniform(0.15, 0.75)
    match = _RETRY_DELAY_RE.search(error_message)
    if match:
        server_delay = float(match.group(1)) + 0.5
        return min(max(exp_delay, server_delay), _MAX_BACKOFF_SECONDS)
    return min(exp_delay, _MAX_BACKOFF_SECONDS)


def generate_content_with_retry(
    contents: Any,
    max_retries: int = 3,
    base_delay: float = 2.0,
) -> str:
    """Invoke the configured Gemini model with exponential backoff on 429 rate limits."""
    cfg = get_settings()
    model = _get_generative_model(cfg.gemini_api_key, cfg.gemini_model)

    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            response = model.generate_content(contents)
            return getattr(response, "text", "").strip()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            msg = str(exc)
            is_rate_limit = "429" in msg or "RESOURCE_EXHAUSTED" in msg
            if is_rate_limit and attempt < max_retries:
                delay = _compute_backoff_delay(msg, attempt, base_delay=base_delay)
                logger.warning(
                    "Gemini rate limit hit (attempt %d/%d); exponential backoff sleeping %.2fs.",
                    attempt + 1,
                    max_retries + 1,
                    delay,
                )
                time.sleep(delay)
                continue
            raise

    assert last_exc is not None
    raise last_exc
