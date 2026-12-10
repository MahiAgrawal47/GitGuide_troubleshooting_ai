"""Typed state definition for the GitGuide LangGraph workflow.

All LangGraph nodes read from and write to this shared state object.
No agent or node should carry its own mutable state outside of GraphState.
"""

from __future__ import annotations

from typing import Optional
from typing_extensions import TypedDict


class GraphState(TypedDict, total=False):
    """Shared state passed between all GitGuide LangGraph nodes.

    Attributes:
        user_query: The original text question submitted by the user.
        uploaded_image: Raw bytes of the uploaded screenshot, or None if absent.
        intent: Classified intent — one of GENERAL, RAG, IMAGE, WEB_SEARCH.
        rewritten_query: Query rewritten by the CRAG agent for better retrieval.
        retrieved_documents: List of retrieved chunk texts from FAISS.
        retrieved_context: Formatted retrieval context passed to the generator.
        retrieved_sources: Structured local KB source metadata for citations.
        vision_context: Structured text extracted by the Vision Agent.
        web_context: Formatted text returned by the Tavily Web Search Agent.
        web_sources: Structured web source metadata (title, url) for citations.
        web_searched: True once Tavily web search has been executed in this run.
        final_context: Assembled context combining all available sources.
        generated_answer: The final answer produced by the Generation Agent.
        grounded: True if Self-RAG verified the answer is grounded, else False.
        crag_retry_count: Counter incremented by the CRAG agent (max MAX_RETRIES).
        self_rag_retry_count: Counter incremented by Self-RAG on failure.
        retrieval_grade: Grade assigned by the Retrieval Grading Agent: GOOD or BAD.
    """

    user_query: str
    uploaded_image: Optional[bytes]
    intent: str
    rewritten_query: str
    retrieved_documents: list[str]
    retrieved_context: str
    retrieved_sources: list[dict[str, str]]
    vision_context: str
    web_context: str
    web_sources: list[dict[str, str]]
    web_searched: bool
    final_context: str
    generated_answer: str
    grounded: bool
    crag_retry_count: int
    self_rag_retry_count: int
    retrieval_grade: str


MAX_RETRIES: int = 2
