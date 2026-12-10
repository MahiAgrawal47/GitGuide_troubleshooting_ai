# GitGuide – AI-Powered Git & GitHub Troubleshooting Assistant

An intelligent, agentic AI assistant that helps developers troubleshoot Git and GitHub errors, resolve merge conflicts, understand Git commands, and debug repository workflows using Retrieval-Augmented Generation (RAG).

---

## Overview

GitGuide is an AI-powered troubleshooting assistant built using LangGraph, FAISS, Google Gemini, and Tavily Search.

Unlike a conventional chatbot that relies only on an LLM's internal knowledge, GitGuide retrieves relevant information from a local knowledge base of official Git and GitHub documentation before generating answers.

It uses a multi-agent architecture with Corrective RAG (CRAG) and Self-RAG to evaluate retrieval quality, refine queries, retrieve additional information when necessary, and verify whether generated responses are grounded in available evidence.

Users can also upload terminal or GitHub screenshots to identify errors through multimodal AI analysis.

---

## Key Features

- **Multi-Agent Architecture:** Uses LangGraph to orchestrate specialized agents for intent classification, retrieval, grading, query refinement, web search, answer generation, and verification.
- **Retrieval-Augmented Generation (RAG):** Retrieves relevant Git and GitHub documentation from a locally stored FAISS vector database.
- **Corrective RAG (CRAG):** Evaluates retrieved documents and rewrites queries when the retrieved context is insufficient, with a limited number of retrieval retries.
- **Self-RAG Verification:** Evaluates generated responses for factual accuracy and evidence grounding, triggering additional retrieval or regeneration when necessary.
- **Multimodal Screenshot Analysis:** Uses Gemini Vision to analyze uploaded terminal and GitHub screenshots and extract relevant error information.
- **Web Search Integration:** Uses Tavily Search as a fallback when local retrieval is insufficient or up-to-date external information is required.
- **Safety-Aware Responses:** Highlights potentially destructive Git commands and provides safer alternatives and warnings.
- **Source Attribution:** Displays retrieved documentation references and external web sources to help users verify answers.
- **Interactive Streamlit Interface:** Provides a simple interface for entering queries, uploading screenshots, and viewing troubleshooting results and execution diagnostics.

---

## System Architecture

GitGuide follows a conditional multi-agent workflow implemented using LangGraph.

### Agent Workflow

- **Intent Agent:** Classifies incoming queries into four categories: `GENERAL`, `RAG`, `IMAGE`, and `WEB_SEARCH`.
- **Vision Agent:** Analyzes uploaded screenshots using Gemini Vision and extracts relevant Git errors and terminal information.
- **Retrieval Agent:** Retrieves relevant document chunks from the local FAISS vector database.
- **Grading Agent:** Evaluates whether the retrieved information is relevant and sufficient.
- **CRAG Agent:** Rewrites queries when retrieval quality is insufficient and triggers another retrieval attempt.
- **Web Search Agent:** Uses Tavily Search to retrieve additional information when local retrieval or answer verification requires external evidence.
- **Generation Agent:** Combines the available context and generates a structured troubleshooting response using Google Gemini.
- **Self-RAG Agent:** Evaluates the generated answer for groundedness and determines whether further evidence or regeneration is required.

### Workflow Diagram

```mermaid
flowchart TD
    A[User Query / Screenshot] --> B[Intent Agent]
    B -->|GENERAL| G[Generation Agent]
    B -->|RAG| C[Retrieval Agent]
    B -->|IMAGE| V[Vision Agent]
    B -->|WEB_SEARCH| W[Web Search Agent]
    V --> C
    C --> D[Grading Agent]
    D -->|GOOD| G
    D -->|BAD| E[CRAG Agent]
    E -->|Retry Available| C
    E -->|Retry Exhausted| W
    W --> G
    G --> H[Self-RAG Agent]
    H -->|PASS| I[Final Response]
    H -->|FAIL: Need Evidence| W
    H -->|FAIL: Regenerate| G
    H -->|Retries Exhausted| I
```

---

## RAG Pipeline

The project implements a local document ingestion and retrieval pipeline.

- **Document Collection:** Collects and normalizes official Git and GitHub documentation into Markdown files.
- **Document Loading:** Loads Markdown, text, and PDF documents from the knowledge base.
- **Text Splitting:** Uses a Markdown- and code-block-aware recursive text splitter to divide documents into manageable chunks while maintaining contextual information.
- **Embedding Generation:** Generates vector embeddings locally using HuggingFace Sentence Transformers.
- **Vector Storage:** Stores document embeddings in a persistent FAISS vector database.
- **Semantic Retrieval:** Retrieves the most relevant document chunks based on the user's query and includes source metadata.

- **Embedding Model:** `sentence-transformers/all-MiniLM-L6-v2`
- **Vector Database:** `FAISS`

The embedding generation and local retrieval process do not require external embedding API calls.

---

## Technology Stack

| Category | Technologies |
| --- | --- |
| Programming Language | Python |
| Frontend | Streamlit |
| Agent Orchestration | LangGraph |
| LLM | Google Gemini |
| Vision Model | Google Gemini Vision |
| RAG Framework | LangChain |
| Vector Database | FAISS |
| Embeddings | HuggingFace Sentence Transformers |
| Web Search | Tavily Search |
| Document Processing | Recursive Character Text Splitter |
| Environment Management | Python-dotenv |

---

## Knowledge Base

The local knowledge base contains Git and GitHub documentation organized into eight major categories:

| Category | Topics Covered |
| --- | --- |
| Git Fundamentals | init, clone, add, commit, status, log, diff, config |
| Branching & Merging | Branches, merge, rebase, checkout, merge conflicts |
| Push & Pull Errors | Push rejections, fetch, pull, remotes, non-fast-forward errors |
| Authentication & SSH | SSH keys, authentication, PATs, permission errors |
| GitHub Repositories | Repository management, forks, pull requests, protected branches |
| Advanced Git | Reset, revert, stash, cherry-pick, reflog, large files |
| GitHub Actions | Workflows, YAML syntax, triggers, variables, secrets |
| Common Errors | Git configuration, line endings, connectivity and common Git errors |

The knowledge base is based on official documentation from:

- [Git Documentation](https://git-scm.com/doc)
- [Pro Git Book](https://git-scm.com/book/en/v2)
- [GitHub Documentation](https://docs.github.com/)

---

## Project Structure

```text
GitGuide/
│
├── agents/
│   ├── intent_agent.py
│   ├── vision_agent.py
│   ├── retrieval_agent.py
│   ├── grading_agent.py
│   ├── crag_agent.py
│   ├── self_rag_agent.py
│   ├── generation_agent.py
│   ├── web_search_agent.py
│   └── llm_utils.py
│
├── config/
│   └── settings.py
│
├── graph/
│   ├── builder.py
│   ├── nodes.py
│   ├── edges.py
│   └── state.py
│
├── knowledge_base/
│   ├── git_fundamentals/
│   ├── branching_merging/
│   ├── push_pull_errors/
│   ├── authentication_ssh/
│   ├── github_repositories/
│   ├── advanced_git/
│   ├── github_actions/
│   ├── common_errors/
│   └── sources/
│
├── prompts/
│   ├── intent_prompt.txt
│   ├── vision_prompt.txt
│   ├── retrieval_prompt.txt
│   ├── grading_prompt.txt
│   ├── crag_prompt.txt
│   ├── generation_prompt.txt
│   ├── self_rag_prompt.txt
│   ├── web_search_prompt.txt
│   └── system_prompt.txt
│
├── rag/
│   ├── document_loader.py
│   ├── text_splitter.py
│   ├── embeddings.py
│   ├── vector_store.py
│   ├── indexer.py
│   └── retriever.py
│
├── scripts/
│   ├── build_knowledge_base.py
│   └── collect_knowledge_base.py
│
├── app.py
├── requirements.txt
├── .env.example
└── README.md
```

---

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/MahiAgrawal47/GitGuide_troubleshooting_ai.git
cd GitGuide
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows:**

```bash
venv\Scripts\activate
```

**macOS / Linux:**

```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root using the provided example:

```bash
cp .env.example .env
```

Add your API credentials:

```env
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
LOG_LEVEL=INFO
```

> Note: Gemini and Tavily API keys are required for the AI-powered application. Local document indexing and FAISS retrieval use HuggingFace embeddings.

### 5. Build the Knowledge Base and FAISS Index

If you want to refresh the official documentation, run:

```bash
python scripts/build_knowledge_base.py --collect
```

Build the FAISS vector index:

```bash
python scripts/build_knowledge_base.py --index
```

Alternatively:

```bash
python -m rag.indexer
```

The indexing process loads the knowledge base, splits documents into chunks, generates embeddings, and saves the FAISS index locally.

### 6. Run the Application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal to access GitGuide.

---

## Example Queries

Try asking GitGuide questions such as:

- Why is my Git push being rejected with a non-fast-forward error?
- How do I resolve merge conflicts?
- What is the difference between `git reset` and `git revert`?
- How do I configure SSH authentication with GitHub?
- Why am I getting `Permission denied (publickey)`?
- How can I undo my last commit?
- How do I remove a large file from Git history?
- Why is my GitHub Actions workflow failing?
- How do I fix `fatal: refusing to merge unrelated histories`?

You can also upload screenshots of terminal errors or GitHub Actions failures for visual troubleshooting.

---

## Limitations

- Requires valid Gemini and Tavily API credentials for AI-powered responses and web search.
- The local knowledge base reflects the documentation available when it was last collected.
- Web search may be required for recently introduced GitHub features or changes.
- GitGuide does not directly access or execute commands on the user's local Git repository. Users need to provide relevant error messages, context, or screenshots.
- Generated answers should be reviewed before executing commands, particularly operations that modify Git history or delete data.

---

## Future Improvements

- Implement conversational memory to support multi-turn troubleshooting sessions.
- Introduce hybrid search combining semantic retrieval with keyword-based search.
- Add automated evaluation of retrieval quality and answer accuracy.
- Implement automated knowledge base updates to keep documentation current.
- Add comprehensive unit and integration testing.
- Improve response latency through optimized retrieval and model invocation.

---

**GitGuide – Making Git and GitHub Troubleshooting Smarter, Safer, and Easier.**
