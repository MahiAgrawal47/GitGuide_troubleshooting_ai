"""Multi-format document loader for GitGuide knowledge base.

Supports Markdown (.md), plain text (.txt), and PDF (.pdf) files organized
across category subdirectories inside ``knowledge_base/``. Preserves source
metadata (title, source URL, category, retrieval date), normalizes text,
skips empty files, and deduplicates identical content.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from pathlib import Path
from typing import Any

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

logger: logging.Logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".md", ".txt", ".pdf"})
_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def normalize_text(text: str) -> str:
    """Clean and normalize extracted document text."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Strip non-printable control characters except newline and tab
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    # Collapse trailing spaces on lines and 3+ blank lines
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _parse_frontmatter(raw_text: str) -> tuple[dict[str, str], str]:
    """Extract simple YAML-style key: value frontmatter from Markdown text."""
    match = _FRONTMATTER_RE.match(raw_text)
    if not match:
        return {}, raw_text

    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip().strip('"').strip("'")

    body = raw_text[match.end():]
    return meta, body


def _load_manifest_lookup(directory: Path) -> dict[str, dict[str, Any]]:
    """Load optional manifest.json keyed by normalized_file or title."""
    manifest_path = directory / "sources" / "manifest.json"
    if not manifest_path.exists():
        return {}
    try:
        entries = json.loads(manifest_path.read_text(encoding="utf-8"))
        lookup: dict[str, dict[str, Any]] = {}
        for entry in entries:
            norm = str(entry.get("normalized_file", "")).replace("\\", "/")
            if norm:
                lookup[norm] = entry
                lookup[Path(norm).name] = entry
        return lookup
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to parse manifest.json: %s", exc)
        return {}


def load_documents_from_directory(directory: Path) -> list[Document]:
    """Recursively load, normalize, and deduplicate knowledge-base documents.

    Skips the ``sources/`` subdirectory (raw HTML archives and manifests) so only
    curated documents are indexed.

    Args:
        directory: Root knowledge base directory.

    Returns:
        List of LangChain ``Document`` objects with preserved source metadata.

    Raises:
        FileNotFoundError: If ``directory`` does not exist or is not a directory.
    """
    if not directory.exists() or not directory.is_dir():
        raise FileNotFoundError(
            f"Knowledge base directory does not exist: '{directory}'."
        )

    manifest_lookup = _load_manifest_lookup(directory)
    documents: list[Document] = []
    seen_hashes: set[str] = set()
    skipped_empty = 0
    skipped_duplicates = 0

    all_files = sorted(
        p for p in directory.rglob("*")
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    for file_path in all_files:
        rel_parts = file_path.relative_to(directory).parts
        # Skip raw archives / manifest documentation inside sources/
        if rel_parts and rel_parts[0] == "sources":
            continue

        category = rel_parts[0] if len(rel_parts) > 1 else "general"
        manifest_meta = manifest_lookup.get(file_path.name, {})
        suffix = file_path.suffix.lower()

        if suffix in {".md", ".txt"}:
            try:
                raw_text = file_path.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                logger.error("Failed to read %s: %s", file_path, exc)
                continue

            fm_meta, body = _parse_frontmatter(raw_text) if suffix == ".md" else ({}, raw_text)
            cleaned = normalize_text(body)
            if not cleaned:
                skipped_empty += 1
                logger.warning("Skipping empty document: %s", file_path)
                continue

            content_hash = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
            if content_hash in seen_hashes:
                skipped_duplicates += 1
                logger.info("Skipping duplicate document content: %s", file_path)
                continue
            seen_hashes.add(content_hash)

            metadata = {
                "source": str(file_path.relative_to(directory)).replace("\\", "/"),
                "title": fm_meta.get("title") or manifest_meta.get("title") or file_path.stem.replace("-", " ").title(),
                "source_url": fm_meta.get("source_url") or manifest_meta.get("url", ""),
                "category": fm_meta.get("category") or category,
                "file_format": fm_meta.get("format") or suffix.lstrip("."),
                "retrieved_at": fm_meta.get("retrieved_at") or manifest_meta.get("retrieved_at", ""),
                "source_type": "local_kb",
            }
            documents.append(Document(page_content=cleaned, metadata=metadata))

        elif suffix == ".pdf":
            try:
                loader = PyPDFLoader(str(file_path))
                pages = loader.load()
            except Exception as exc:  # noqa: BLE001
                logger.error("Failed to load PDF %s: %s", file_path, exc)
                continue

            for page_doc in pages:
                cleaned = normalize_text(page_doc.page_content)
                if not cleaned:
                    skipped_empty += 1
                    continue
                content_hash = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
                if content_hash in seen_hashes:
                    skipped_duplicates += 1
                    continue
                seen_hashes.add(content_hash)

                merged_meta = {
                    **page_doc.metadata,
                    "source": str(file_path.relative_to(directory)).replace("\\", "/"),
                    "title": manifest_meta.get("title") or file_path.stem.replace("-", " ").title(),
                    "source_url": manifest_meta.get("url", ""),
                    "category": category,
                    "file_format": "pdf",
                    "retrieved_at": manifest_meta.get("retrieved_at", ""),
                    "source_type": "local_kb",
                }
                documents.append(Document(page_content=cleaned, metadata=merged_meta))

    logger.info(
        "Loaded %d documents from '%s' (skipped %d empty, %d duplicates).",
        len(documents),
        directory,
        skipped_empty,
        skipped_duplicates,
    )
    return documents

