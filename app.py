"""Streamlit frontend for GitGuide – AI-Powered Git & GitHub Troubleshooting Assistant."""

from __future__ import annotations

import time
from pathlib import Path

import streamlit as st

from agents.retrieval_agent import set_vector_store_cache
from config.settings import validate_environment
from graph.builder import build_graph
from rag.embeddings import get_embeddings_model
from rag.vector_store import load_vector_store, validate_vector_store_dir

EXAMPLE_QUERIES: list[str] = [
    "Why is my Git push being rejected?",
    "How do I resolve merge conflicts?",
    "How do I configure SSH authentication?",
    "How do I undo my last commit?",
    "What is the difference between git reset and git revert?",
    "Why am I getting a non-fast-forward error?",
]


def init_page_config() -> None:
    """Initialize the Streamlit page configuration."""
    st.set_page_config(
        page_title="GitGuide – Git & GitHub Troubleshooting Assistant",
        page_icon="🛠️",
        layout="wide",
        initial_sidebar_state="expanded",
    )


@st.cache_resource(show_spinner="Loading local Sentence Transformers embedding model...")
def get_cached_embeddings():
    """Load and cache the local HuggingFace embedding model once across reruns."""
    return get_embeddings_model()


@st.cache_resource(show_spinner="Loading persisted GitGuide FAISS index...")
def get_cached_vector_store():
    """Load and cache the persisted FAISS vector store once across reruns."""
    index_dir = Path(__file__).resolve().parent / "faiss_index"
    embeddings = get_cached_embeddings()
    return load_vector_store(index_dir, embeddings)


@st.cache_resource(show_spinner="Compiling GitGuide LangGraph workflow...")
def get_cached_graph():
    """Compile and cache the LangGraph workflow once across reruns."""
    return build_graph()


def _check_system_readiness() -> tuple[list[str], str | None]:
    """Check required API keys and FAISS index status without throwing."""
    missing_env = validate_environment()
    index_error: str | None = None
    try:
        index_dir = Path(__file__).resolve().parent / "faiss_index"
        validate_vector_store_dir(index_dir)
    except FileNotFoundError as exc:
        index_error = str(exc)
    return missing_env, index_error


def _warm_cached_resources(index_error: str | None) -> str | None:
    """Preload and bind cached resources so queries never reload embeddings or FAISS."""
    try:
        get_cached_graph()
        if index_error is None:
            vector_store = get_cached_vector_store()
            set_vector_store_cache(vector_store)
        return None
    except Exception as exc:  # noqa: BLE001
        return str(exc)


def render_sidebar(missing_env: list[str], index_error: str | None, resource_error: str | None) -> None:
    """Render sidebar with branding, status checks, example queries, and reset button."""
    with st.sidebar:
        st.title("🛠️ GitGuide")
        st.caption("AI-Powered Git & GitHub Troubleshooting Assistant")
        st.markdown("---")

        st.markdown("### About GitGuide")
        st.info(
            "GitGuide diagnoses Git errors, explains commands, resolves merge conflicts, "
            "and troubleshoots SSH, authentication, remotes, and GitHub Actions using "
            "LangGraph, FAISS RAG, Self-RAG, Corrective RAG, and Tavily Search."
        )

        st.markdown("### System Status")
        if missing_env:
            st.warning(f"Missing env vars: `{', '.join(missing_env)}`")
        else:
            st.success("API keys configured")

        if index_error:
            st.warning("FAISS index not built yet. Run `python scripts/build_knowledge_base.py --index`.")
        elif resource_error:
            st.error(f"Embedding/FAISS load error: {resource_error}")
        else:
            st.success("Cached FAISS & local embeddings ready")

        st.markdown("---")
        st.markdown("### Example Queries")
        for idx, example in enumerate(EXAMPLE_QUERIES):
            if st.button(example, key=f"example_q_{idx}", use_container_width=True):
                st.session_state["question_input"] = example

        st.markdown("---")
        if st.button("Reset Session", type="primary", use_container_width=True):
            st.session_state.clear()
            st.rerun()


def _render_sources(result: dict) -> None:
    """Display local knowledge base sources and Tavily web sources clearly separated."""
    local_sources = result.get("retrieved_sources") or []
    web_sources = result.get("web_sources") or []

    if not local_sources and not web_sources:
        return

    with st.expander("📚 Documentation & Source References", expanded=True):
        if local_sources:
            st.markdown("**Local Official Knowledge Base (FAISS)**")
            for src in local_sources:
                title = src.get("title") or src.get("file") or "Local Document"
                category = src.get("category", "general")
                url = src.get("url", "")
                if url:
                    st.markdown(f"- [{title}]({url}) (`{category}`)")
                else:
                    st.markdown(f"- {title} (`{category}`)")

        if web_sources:
            st.markdown("**External Web Search Results (Tavily)**")
            for src in web_sources:
                title = src.get("title") or "Web Result"
                url = src.get("url", "")
                badge = "Official Docs" if src.get("official") == "true" else "External Web"
                if url:
                    st.markdown(f"- [{title}]({url}) — *{badge}*")
                else:
                    st.markdown(f"- {title} — *{badge}*")


def _render_diagnostics(result: dict, elapsed_seconds: float | None = None) -> None:
    """Display concise pipeline diagnostics for transparency."""
    intent = result.get("intent", "N/A")
    grade = result.get("retrieval_grade", "N/A")
    grounded = result.get("grounded")
    crag_retries = result.get("crag_retry_count", 0)
    web_used = result.get("web_searched", False)

    cols = st.columns(6 if elapsed_seconds is not None else 5)
    cols[0].metric("Intent", intent)
    cols[1].metric("Retrieval Grade", grade or "N/A")
    cols[2].metric("CRAG Retries", crag_retries)
    cols[3].metric("Tavily Used", "Yes" if web_used else "No")
    cols[4].metric("Self-RAG", "PASS" if grounded else "FAIL" if grounded is False else "N/A")
    if elapsed_seconds is not None:
        cols[5].metric("Latency", f"{elapsed_seconds:.2f}s")


def main() -> None:
    """Main Streamlit application layout and execution."""
    init_page_config()
    missing_env, index_error = _check_system_readiness()
    resource_error = _warm_cached_resources(index_error)
    render_sidebar(missing_env, index_error, resource_error)

    if "history" not in st.session_state:
        st.session_state["history"] = []

    st.markdown(
        """
        <style>
        .main-header {
            font-size: 2.3rem;
            font-weight: 700;
            color: #0F172A;
            margin-bottom: 0.25rem;
        }
        .sub-header {
            font-size: 1.05rem;
            color: #475569;
            margin-bottom: 1.5rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="main-header">GitGuide – Git & GitHub Troubleshooting Assistant</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="sub-header">Your AI-powered companion for debugging Git errors, '
        "resolving merge conflicts and mastering GitHub workflows.</div>",
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns([3, 2], gap="large")

    with col1:
        st.markdown("#### Describe Your Git or GitHub Issue")
        user_question = st.text_area(
            "Question Input",
            key="question_input",
            placeholder=(
                "Paste a Git error message or ask a question, e.g.:\n"
                "error: failed to push some refs to 'origin' (non-fast-forward)"
            ),
            height=220,
            label_visibility="collapsed",
        )

    with col2:
        st.markdown("#### Upload Terminal / GitHub Screenshot (Optional)")
        uploaded_image = st.file_uploader(
            "Screenshot Input",
            type=["png", "jpg", "jpeg"],
            label_visibility="collapsed",
        )
        if uploaded_image is not None:
            st.image(uploaded_image, caption="Screenshot Preview", use_container_width=True)

    btn_col1, btn_col2, _ = st.columns([2, 2, 6])
    with btn_col1:
        generate_btn = st.button("Troubleshoot", type="primary", use_container_width=True)
    with btn_col2:
        if st.button("Clear Input", use_container_width=True):
            st.session_state["question_input"] = ""
            st.rerun()

    if generate_btn:
        cleaned_question = (user_question or "").strip()
        if not cleaned_question:
            st.error("Please enter a Git or GitHub question or error message.", icon="🚨")
        elif missing_env:
            st.error(
                f"Missing required environment variable(s): {', '.join(missing_env)}. "
                "Copy `.env.example` to `.env`, add your API keys, and restart Streamlit.",
                icon="🔑",
            )
        elif resource_error:
            st.error(f"Cached RAG resources failed to load: {resource_error}", icon="📂")
        else:
            with st.spinner("Analyzing query, retrieving documentation, and verifying answer..."):
                try:
                    t0 = time.perf_counter()
                    workflow_app = get_cached_graph()
                    if index_error is None:
                        set_vector_store_cache(get_cached_vector_store())

                    image_bytes = uploaded_image.getvalue() if uploaded_image else None
                    initial_state = {
                        "user_query": cleaned_question,
                        "uploaded_image": image_bytes,
                    }
                    result = workflow_app.invoke(initial_state)
                    elapsed = time.perf_counter() - t0
                    answer = result.get("generated_answer", "")

                    if answer:
                        st.session_state["history"].insert(
                            0,
                            {
                                "query": cleaned_question,
                                "result": result,
                                "elapsed": elapsed,
                            },
                        )
                    else:
                        st.warning("GitGuide processed the request but returned an empty response.", icon="⚠️")

                except FileNotFoundError as exc:
                    st.error(f"Knowledge base index error: {exc}", icon="📂")
                except ValueError as exc:
                    st.error(f"Configuration or input error: {exc}", icon="🚨")
                except Exception as exc:  # noqa: BLE001
                    st.error(f"Troubleshooting pipeline failed: {exc}", icon="🚨")

    if st.session_state["history"]:
        st.markdown("---")
        latest = st.session_state["history"][0]
        st.success("Troubleshooting analysis complete.", icon="✅")
        _render_diagnostics(latest["result"], latest.get("elapsed"))
        st.markdown("### GitGuide Response")
        with st.container(border=True):
            st.markdown(latest["result"].get("generated_answer", ""))
        _render_sources(latest["result"])

        if len(st.session_state["history"]) > 1:
            with st.expander(f"Previous Queries ({len(st.session_state['history']) - 1})"):
                for item in st.session_state["history"][1:]:
                    st.markdown(f"**Q:** {item['query']}")
                    st.markdown(item["result"].get("generated_answer", ""))
                    st.markdown("---")


if __name__ == "__main__":
    main()
