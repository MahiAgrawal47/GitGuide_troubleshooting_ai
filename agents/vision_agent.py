"""Vision analysis agent using Gemini multimodal capabilities for GitGuide."""

from __future__ import annotations

import io
import logging
from pathlib import Path

from PIL import Image

from agents.llm_utils import generate_content_with_retry

logger: logging.Logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "vision_prompt.txt"
_VISION_PROMPT: str = _PROMPT_PATH.read_text(encoding="utf-8")


def analyze_image(image_bytes: bytes) -> str:
    """Analyze a Git terminal or GitHub UI screenshot using Gemini Vision."""
    if not image_bytes:
        raise ValueError("image_bytes must not be empty.")

    try:
        image = Image.open(io.BytesIO(image_bytes))
        vision_text = generate_content_with_retry([_VISION_PROMPT, image])
        logger.info("Vision analysis complete — %d characters extracted.", len(vision_text))
        return vision_text
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.error("Vision analysis failed: %s", exc)
        raise RuntimeError(f"Vision analysis failed: {exc}") from exc
