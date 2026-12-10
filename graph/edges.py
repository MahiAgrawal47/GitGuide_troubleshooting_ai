"""LangGraph conditional edge routing functions for GitGuide."""

from __future__ import annotations

import logging

from graph.state import GraphState, MAX_RETRIES

logger: logging.Logger = logging.getLogger(__name__)


def route_by_intent(state: GraphState) -> str:
    """Select the next node based on the classified intent."""
    intent = state.get("intent", "RAG")
    routes: dict[str, str] = {
        "GENERAL": "generation_agent",
        "IMAGE": "vision_agent",
        "WEB_SEARCH": "web_search_agent",
        "RAG": "retrieval_agent",
    }
    destination = routes.get(intent, "retrieval_agent")
    logger.info("Intent '%s' -> %s", intent, destination)
    return destination


def route_by_grading(state: GraphState) -> str:
    """Route GOOD local retrieval directly to generation, or BAD to CRAG rewrite."""
    grade = state.get("retrieval_grade", "BAD")
    if grade == "GOOD":
        logger.info("Retrieval grade GOOD -> generation_agent")
        return "generation_agent"

    logger.info("Retrieval grade BAD -> crag_agent")
    return "crag_agent"


def route_after_crag(state: GraphState) -> str:
    """Retry FAISS retrieval while retries remain, else fall back to Tavily web search."""
    crag_retry_count = state.get("crag_retry_count", 0)
    if crag_retry_count < MAX_RETRIES:
        logger.info("CRAG retry %d/%d -> retrieval_agent", crag_retry_count, MAX_RETRIES)
        return "retrieval_agent"

    logger.warning(
        "CRAG retry limit reached (%d/%d) -> web_search_agent",
        crag_retry_count,
        MAX_RETRIES,
    )
    return "web_search_agent"


def route_by_self_rag(state: GraphState) -> str:
    """Route on Self-RAG groundedness verdict.

    - PASS -> END
    - FAIL with retries left:
        - If web search hasn't been tried yet (and intent != GENERAL), route to
          web_search_agent to enrich evidence before regenerating.
        - Otherwise retry generation_agent.
    - Retries exhausted -> END
    """
    grounded = state.get("grounded", True)
    self_rag_retry_count = state.get("self_rag_retry_count", 0)

    if grounded:
        logger.info("Self-RAG PASS -> END")
        return "end"

    if self_rag_retry_count < MAX_RETRIES:
        if state.get("intent") != "GENERAL" and not state.get("web_searched", False):
            logger.info(
                "Self-RAG FAIL without web context — escalating to web_search_agent (%d/%d)",
                self_rag_retry_count,
                MAX_RETRIES,
            )
            return "web_search_agent"

        logger.info(
            "Self-RAG FAIL — retrying generation (%d/%d)",
            self_rag_retry_count,
            MAX_RETRIES,
        )
        return "generation_agent"

    logger.warning(
        "Self-RAG retry limit reached (%d/%d) -> END",
        self_rag_retry_count,
        MAX_RETRIES,
    )
    return "end"
