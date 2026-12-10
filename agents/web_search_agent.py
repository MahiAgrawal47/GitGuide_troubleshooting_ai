"""Web Search agent for GitGuide using Tavily.

Optimizes the query using prompts/web_search_prompt.txt, prioritizes official
Git (git-scm.com) and GitHub (docs.github.com) documentation, preserves source
URLs, and handles Tavily errors gracefully without crashing the pipeline.
"""

from __future__ import annotations

import logging
from pathlib import Path

from tavily import TavilyClient

from agents.llm_utils import generate_content_with_retry
from config.settings import get_settings

logger: logging.Logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "web_search_prompt.txt"
_WEB_SEARCH_PROMPT: str = _PROMPT_PATH.read_text(encoding="utf-8")

_OFFICIAL_DOMAINS: list[str] = ["git-scm.com", "docs.github.com"]


def _optimise_query(query: str) -> str:
    """Rewrite the query into a focused Tavily search string when needed."""
    tokens = query.strip().split()
    lower_q = query.lower()
    # Avoid an extra Gemini call if the query is already a concise keyword query
    if len(tokens) <= 10 and ("git" in lower_q or "github" in lower_q) and not any(
        filler in lower_q for filler in ("why ", "how ", "what ", "please", "help")
    ):
        logger.info("Skipping web query optimisation — query already concise: '%s'", query)
        return query

    prompt = _WEB_SEARCH_PROMPT.format(query=query)

    try:
        optimised = generate_content_with_retry(prompt)
        if not optimised:
            logger.warning("Empty optimised query returned — using original.")
            return query

        logger.info("Web search query optimised: '%s' -> '%s'", query, optimised)
        return optimised

    except Exception as exc:  # noqa: BLE001
        logger.warning("Web query optimisation failed: %s — using original query.", exc)
        return query


def _format_tavily_response(response: dict) -> tuple[str, list[dict[str, str]]]:
    """Format Tavily response while preserving source URLs and titles."""
    context_parts: list[str] = []
    web_sources: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    answer = (response.get("answer") or "").strip()
    if answer:
        context_parts.append(f"[Tavily Summary]\n{answer}")

    for idx, result in enumerate(response.get("results", []), start=1):
        title = (result.get("title") or "").strip() or f"Web Result {idx}"
        url = (result.get("url") or "").strip()
        content = (result.get("content") or "").strip()

        if not content and not title:
            continue

        is_official = any(domain in url for domain in _OFFICIAL_DOMAINS)
        trust_label = "Official Docs" if is_official else "External Web"
        header = f"[Web Source {idx} ({trust_label}): {title}"
        if url:
            header += f" | URL: {url}"
        header += "]"

        context_parts.append(f"{header}\n{content}")
        if url and url not in seen_urls:
            seen_urls.add(url)
            web_sources.append(
                {
                    "title": title,
                    "url": url,
                    "source_type": "web_search",
                    "official": str(is_official).lower(),
                }
            )

    return "\n\n---\n\n".join(context_parts).strip(), web_sources


def search_web_with_sources(
    query: str,
    skip_optimise: bool = False,
) -> tuple[str, list[dict[str, str]]]:
    """Search official Git/GitHub docs and web fallback via Tavily.

    Returns:
        Tuple of (formatted web context, list of web source metadata dicts).
        Returns ("", []) gracefully if Tavily fails or returns no results.
    """
    cfg = get_settings()
    client = TavilyClient(api_key=cfg.tavily_api_key)
    optimised_query = query if skip_optimise else _optimise_query(query)

    try:
        # 1. Prioritize official Git and GitHub documentation first
        official_resp = client.search(
            query=optimised_query,
            search_depth="advanced",
            max_results=5,
            include_answer=True,
            include_raw_content=False,
            include_domains=_OFFICIAL_DOMAINS,
        )
        results = list(official_resp.get("results", []))

        # 2. If official docs returned fewer than 2 hits, supplement with general web search
        if len(results) < 2:
            general_resp = client.search(
                query=f"{optimised_query} git github",
                search_depth="basic",
                max_results=4,
                include_answer=not bool(official_resp.get("answer")),
                include_raw_content=False,
            )
            existing_urls = {r.get("url") for r in results if r.get("url")}
            for item in general_resp.get("results", []):
                if item.get("url") not in existing_urls:
                    results.append(item)
            combined_resp = {
                "answer": official_resp.get("answer") or general_resp.get("answer", ""),
                "results": results[:5],
            }
        else:
            combined_resp = official_resp

        web_context, web_sources = _format_tavily_response(combined_resp)
        if not web_context:
            logger.warning("Tavily web search returned no usable results.")
            return "", []

        logger.info("Tavily search retrieved %d chars across %d URLs.", len(web_context), len(web_sources))
        return web_context, web_sources

    except Exception as exc:  # noqa: BLE001
        logger.error("Tavily web search failed gracefully: %s", exc)
        return "", []


def search_web(query: str) -> str:
    """Search the web for Git and GitHub troubleshooting information."""
    web_context, _ = search_web_with_sources(query)
    return web_context