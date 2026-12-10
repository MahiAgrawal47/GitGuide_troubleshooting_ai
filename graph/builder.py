"""LangGraph workflow builder for GitGuide – Git & GitHub Troubleshooting AI."""

from __future__ import annotations

import logging

from langgraph.graph import END, StateGraph

from graph.edges import (
    route_after_crag,
    route_by_grading,
    route_by_intent,
    route_by_self_rag,
)
from graph.nodes import (
    run_crag_agent,
    run_generation_agent,
    run_grading_agent,
    run_intent_agent,
    run_retrieval_agent,
    run_self_rag_agent,
    run_vision_agent,
    run_web_search_agent,
)
from graph.state import GraphState

logger: logging.Logger = logging.getLogger(__name__)


def build_graph():
    """Build and compile the GitGuide LangGraph workflow.

    Graph topology
    --------------
    intent_agent
        ├─ GENERAL    ────────────────► generation_agent
        ├─ IMAGE      ────────────────► vision_agent ──► retrieval_agent
        ├─ WEB_SEARCH ────────────────► web_search_agent ──► generation_agent
        └─ RAG        ────────────────► retrieval_agent
                                             └──► grading_agent
                                                      ├─ GOOD ──► generation_agent
                                                      └─ BAD  ──► crag_agent
                                                                      ├─ retry < MAX ──► retrieval_agent
                                                                      └─ exhausted   ──► web_search_agent ──► generation_agent
    generation_agent ──► self_rag_agent
                              ├─ PASS ────────────────────────────────────► END
                              ├─ FAIL (no web yet) ──► web_search_agent ──► generation_agent
                              ├─ FAIL (web tried, retry < MAX) ──► generation_agent
                              └─ FAIL (exhausted) ────────────────────────► END
    """
    workflow: StateGraph = StateGraph(GraphState)

    workflow.add_node("intent_agent", run_intent_agent)
    workflow.add_node("vision_agent", run_vision_agent)
    workflow.add_node("retrieval_agent", run_retrieval_agent)
    workflow.add_node("grading_agent", run_grading_agent)
    workflow.add_node("crag_agent", run_crag_agent)
    workflow.add_node("web_search_agent", run_web_search_agent)
    workflow.add_node("generation_agent", run_generation_agent)
    workflow.add_node("self_rag_agent", run_self_rag_agent)

    workflow.set_entry_point("intent_agent")

    workflow.add_conditional_edges(
        "intent_agent",
        route_by_intent,
        {
            "vision_agent": "vision_agent",
            "retrieval_agent": "retrieval_agent",
            "web_search_agent": "web_search_agent",
            "generation_agent": "generation_agent",
        },
    )

    workflow.add_edge("vision_agent", "retrieval_agent")
    workflow.add_edge("retrieval_agent", "grading_agent")

    workflow.add_conditional_edges(
        "grading_agent",
        route_by_grading,
        {
            "generation_agent": "generation_agent",
            "crag_agent": "crag_agent",
        },
    )

    workflow.add_conditional_edges(
        "crag_agent",
        route_after_crag,
        {
            "retrieval_agent": "retrieval_agent",
            "web_search_agent": "web_search_agent",
        },
    )

    workflow.add_edge("web_search_agent", "generation_agent")
    workflow.add_edge("generation_agent", "self_rag_agent")

    workflow.add_conditional_edges(
        "self_rag_agent",
        route_by_self_rag,
        {
            "web_search_agent": "web_search_agent",
            "generation_agent": "generation_agent",
            "end": END,
        },
    )

    app = workflow.compile()
    logger.info("GitGuide LangGraph workflow compiled successfully.")
    return app
