"""LangGraph node functions for the GitGuide workflow."""

from __future__ import annotations

import logging
from typing import Any

from agents.crag_agent import rewrite_query
from agents.generation_agent import generate_answer
from agents.grading_agent import grade_retrieval
from agents.intent_agent import classify_intent
from agents.retrieval_agent import retrieve_documents_with_sources
from agents.self_rag_agent import verify_answer
from agents.vision_agent import analyze_image
from agents.web_search_agent import search_web_with_sources
from graph.state import GraphState

logger: logging.Logger = logging.getLogger(__name__)


def run_intent_agent(state: GraphState) -> dict[str, Any]:
    """Classify the user query intent."""
    logger.info("Node: intent_agent")
    intent = classify_intent(
        user_query=state["user_query"],
        has_image=state.get("uploaded_image") is not None,
    )
    return {"intent": intent}


def run_vision_agent(state: GraphState) -> dict[str, Any]:
    """Analyze the uploaded screenshot and extract Git/GitHub error details."""
    logger.info("Node: vision_agent")
    image_bytes: bytes | None = state.get("uploaded_image")

    if not image_bytes:
        logger.warning("vision_agent called with no image in state.")
        return {"vision_context": ""}

    vision_text = analyze_image(image_bytes)
    return {"vision_context": vision_text}


def run_retrieval_agent(state: GraphState) -> dict[str, Any]:
    """Retrieve relevant Git/GitHub documentation from the local FAISS index."""
    logger.info("Node: retrieval_agent")

    query = state.get("rewritten_query") or state["user_query"]
    vision_context = (state.get("vision_context") or "").strip()
    if vision_context and not state.get("rewritten_query"):
        query = f"{query}\n{vision_context[:400]}".strip()

    documents, context, sources = retrieve_documents_with_sources(query)

    return {
        "retrieved_documents": documents,
        "retrieved_context": context,
        "retrieved_sources": sources,
    }


def run_grading_agent(state: GraphState) -> dict[str, Any]:
    """Grade the relevance and sufficiency of the retrieved context."""
    logger.info("Node: grading_agent")
    query = state.get("rewritten_query") or state["user_query"]
    grade = grade_retrieval(
        query=query,
        context=state.get("retrieved_context", ""),
    )
    return {"retrieval_grade": grade}


def run_crag_agent(state: GraphState) -> dict[str, Any]:
    """Rewrite the query and increment the CRAG retry counter."""
    logger.info("Node: crag_agent")
    current_query = state.get("rewritten_query") or state["user_query"]
    rewritten = rewrite_query(current_query)
    crag_retry_count = state.get("crag_retry_count", 0) + 1
    logger.info("CRAG crag_retry_count -> %d", crag_retry_count)
    return {"rewritten_query": rewritten, "crag_retry_count": crag_retry_count}


def run_web_search_agent(state: GraphState) -> dict[str, Any]:
    """Search the web via Tavily for official Git/GitHub documentation and fixes."""
    logger.info("Node: web_search_agent")

    rewritten = (state.get("rewritten_query") or "").strip()
    query = rewritten or state["user_query"]
    vision_context = (state.get("vision_context") or "").strip()
    if vision_context and not rewritten:
        query = f"{query} {vision_context[:250]}".strip()

    # Skip redundant LLM query rewrite if CRAG already produced a rewritten query
    web_context, web_sources = search_web_with_sources(
        query,
        skip_optimise=bool(rewritten),
    )

    return {
        "web_context": web_context,
        "web_sources": web_sources,
        "web_searched": True,
    }


def run_generation_agent(state: GraphState) -> dict[str, Any]:
    """Generate the grounded troubleshooting response and assemble final_context."""
    logger.info("Node: generation_agent")
    retrieved_context = state.get("retrieved_context", "")
    vision_context = state.get("vision_context", "")
    web_context = state.get("web_context", "")

    answer = generate_answer(
        query=state["user_query"],
        retrieved_context=retrieved_context,
        vision_context=vision_context,
        web_context=web_context,
    )

    final_context = "\n\n".join(
        c.strip() for c in [vision_context, retrieved_context, web_context] if c and c.strip()
    )

    return {"generated_answer": answer, "final_context": final_context}


def run_self_rag_agent(state: GraphState) -> dict[str, Any]:
    """Verify answer groundedness and increment self_rag_retry_count on failure."""
    logger.info("Node: self_rag_agent")
    verdict = verify_answer(
        query=state["user_query"],
        context=state.get("final_context", ""),
        answer=state.get("generated_answer", ""),
    )
    grounded = verdict == "PASS"
    self_rag_retry_count = state.get("self_rag_retry_count", 0)

    if not grounded:
        self_rag_retry_count += 1
        logger.info("Self-RAG FAIL — self_rag_retry_count -> %d", self_rag_retry_count)

    return {"grounded": grounded, "self_rag_retry_count": self_rag_retry_count}
