"""CLI helper to collect Git/GitHub documentation and/or build the FAISS index."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rag.indexer import run_indexing_pipeline
from scripts.collect_knowledge_base import collect_all


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build GitGuide knowledge base and/or local FAISS vector store."
    )
    parser.add_argument(
        "--collect",
        action="store_true",
        help="Download and normalize official Git and GitHub documentation.",
    )
    parser.add_argument(
        "--index",
        action="store_true",
        help="Build and save the local FAISS vector index from knowledge_base/.",
    )
    args = parser.parse_args()

    # Default to indexing if neither flag is passed
    run_collect = args.collect
    run_index = args.index or not args.collect

    if run_collect:
        entries = collect_all()
        print(f"Collected {len(entries)} official documents.")

    if run_index:
        summary = run_indexing_pipeline()
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
