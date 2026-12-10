"""Generation agent for GitGuide – Git & GitHub Troubleshooting Assistant."""

from __future__ import annotations

import logging
from pathlib import Path

from agents.llm_utils import generate_content_with_retry

logger: logging.Logger = logging.getLogger(__name__)

_PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
_SYSTEM_PROMPT: str = (_PROMPTS_DIR / "system_prompt.txt").read_text(encoding="utf-8")
_GENERATION_PROMPT: str = (_PROMPTS_DIR / "generation_prompt.txt").read_text(encoding="utf-8")

_CONTEXT_BLOCK = """<retrieved_context>
{context}
</retrieved_context>

Use the retrieved evidence above as your primary ground truth."""

_NO_CONTEXT_BLOCK = (
    "No local documentation or web search context was retrieved. "
    "Only answer if this is a straightforward Git fundamental; otherwise explicitly state "
    "that retrieved evidence is insufficient and ask the user for the exact command and full error output."
)


def _assemble_context(
    retrieved_context: str,
    vision_context: str,
    web_context: str,
) -> str:
    """Combine all available context sources with clear origin labels."""
    sections: list[str] = []
    if vision_context and vision_context.strip():
        sections.append(f"## Screenshot / Image Analysis\n{vision_context.strip()}")
    if retrieved_context and retrieved_context.strip():
        sections.append(f"## Local Official Documentation (FAISS Knowledge Base)\n{retrieved_context.strip()}")
    if web_context and web_context.strip():
        sections.append(f"## External Web Search Results (Tavily)\n{web_context.strip()}")
    return "\n\n".join(sections)


def generate_answer(
    query: str,
    retrieved_context: str = "",
    vision_context: str = "",
    web_context: str = "",
) -> str:
    """Generate a grounded Git & GitHub troubleshooting answer using Gemini."""
    combined = _assemble_context(retrieved_context, vision_context, web_context)
    context_block = _CONTEXT_BLOCK.format(context=combined) if combined else _NO_CONTEXT_BLOCK

    prompt = _GENERATION_PROMPT.format(
        system_prompt=_SYSTEM_PROMPT,
        context_block=context_block,
        query=query,
    )

    try:
        answer = generate_content_with_retry(prompt)
        logger.info("Answer generated — %d characters.", len(answer))
        return answer
    except Exception as exc:  # noqa: BLE001
        logger.error("Generation failed: %s", exc)
        raise RuntimeError(f"Generation failed: {exc}") from exc
