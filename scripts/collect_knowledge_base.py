"""Collect and normalize official Git and GitHub documentation into knowledge_base/.

Fetches official HTML documentation pages from git-scm.com and docs.github.com,
extracts clean article content (stripping navigation, headers, footers, scripts,
and cookie banners), saves the raw HTML archive in knowledge_base/sources/raw/,
writes normalized Markdown files with metadata headers into category directories,
and builds knowledge_base/sources/manifest.json and MANIFEST.md.
"""

from __future__ import annotations

import json
import logging
import re
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
KB_ROOT = PROJECT_ROOT / "knowledge_base"
RAW_DIR = KB_ROOT / "sources" / "raw"
MANIFEST_JSON = KB_ROOT / "sources" / "manifest.json"
MANIFEST_MD = KB_ROOT / "sources" / "MANIFEST.md"


@dataclass(frozen=True)
class SourceSpec:
    """Specification of an official documentation page to retrieve."""

    slug: str
    title: str
    category: str
    url: str
    description: str


SOURCES: list[SourceSpec] = [
    # A. Git Fundamentals
    SourceSpec(
        slug="git-init",
        title="git-init Reference",
        category="git_fundamentals",
        url="https://git-scm.com/docs/git-init",
        description="Official Git manual for git init: creating or reinitializing repositories and .git structure.",
    ),
    SourceSpec(
        slug="git-clone",
        title="git-clone Reference",
        category="git_fundamentals",
        url="https://git-scm.com/docs/git-clone",
        description="Official Git manual for git clone: cloning remote repositories locally.",
    ),
    SourceSpec(
        slug="git-add",
        title="git-add Reference",
        category="git_fundamentals",
        url="https://git-scm.com/docs/git-add",
        description="Official Git manual for git add: staging working directory changes into the index.",
    ),
    SourceSpec(
        slug="git-commit",
        title="git-commit Reference",
        category="git_fundamentals",
        url="https://git-scm.com/docs/git-commit",
        description="Official Git manual for git commit: recording staged snapshots to repository history.",
    ),
    SourceSpec(
        slug="git-status",
        title="git-status Reference",
        category="git_fundamentals",
        url="https://git-scm.com/docs/git-status",
        description="Official Git manual for git status: inspecting working tree and staging area status.",
    ),
    SourceSpec(
        slug="git-log",
        title="git-log Reference",
        category="git_fundamentals",
        url="https://git-scm.com/docs/git-log",
        description="Official Git manual for git log: viewing commit history and formatting log output.",
    ),
    SourceSpec(
        slug="git-diff",
        title="git-diff Reference",
        category="git_fundamentals",
        url="https://git-scm.com/docs/git-diff",
        description="Official Git manual for git diff: comparing working tree, staging area, and commits.",
    ),
    SourceSpec(
        slug="git-config",
        title="git-config Reference",
        category="git_fundamentals",
        url="https://git-scm.com/docs/git-config",
        description="Official Git manual for git config: configuring user identity, line endings, and repository settings.",
    ),
    SourceSpec(
        slug="progit-recording-changes",
        title="Pro Git: Recording Changes to the Repository",
        category="git_fundamentals",
        url="https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository",
        description="Pro Git chapter covering tracked/untracked files, staging area, committing, and status.",
    ),
    SourceSpec(
        slug="progit-what-is-git",
        title="Pro Git: What is Git?",
        category="git_fundamentals",
        url="https://git-scm.com/book/en/v2/Getting-Started-What-is-Git%3F",
        description="Pro Git chapter explaining Git snapshots, the three states (modified, staged, committed), and three sections.",
    ),
    # B. Branching and Merging
    SourceSpec(
        slug="git-branch",
        title="git-branch Reference",
        category="branching_merging",
        url="https://git-scm.com/docs/git-branch",
        description="Official Git manual for listing, creating, renaming, and deleting branches.",
    ),
    SourceSpec(
        slug="git-switch",
        title="git-switch Reference",
        category="branching_merging",
        url="https://git-scm.com/docs/git-switch",
        description="Official Git manual for switching branches and creating branches cleanly.",
    ),
    SourceSpec(
        slug="git-checkout",
        title="git-checkout Reference",
        category="branching_merging",
        url="https://git-scm.com/docs/git-checkout",
        description="Official Git manual for checkout, detached HEAD state, and restoring paths.",
    ),
    SourceSpec(
        slug="git-merge",
        title="git-merge Reference",
        category="branching_merging",
        url="https://git-scm.com/docs/git-merge",
        description="Official Git manual for merging branches, resolving conflicts, and --allow-unrelated-histories.",
    ),
    SourceSpec(
        slug="progit-basic-branching-merging",
        title="Pro Git: Basic Branching and Merging",
        category="branching_merging",
        url="https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging",
        description="Pro Git chapter on branching, fast-forward merges, three-way merges, and resolving basic merge conflicts.",
    ),
    SourceSpec(
        slug="progit-branches-in-a-nutshell",
        title="Pro Git: Branches in a Nutshell",
        category="branching_merging",
        url="https://git-scm.com/book/en/v2/Git-Branching-Branches-in-a-Nutshell",
        description="Pro Git chapter explaining commit pointers, HEAD, and branch creation.",
    ),
    SourceSpec(
        slug="progit-rebasing",
        title="Pro Git: Rebasing",
        category="branching_merging",
        url="https://git-scm.com/book/en/v2/Git-Branching-Rebasing",
        description="Pro Git chapter comparing merge vs rebase and explaining the perils of rebasing public commits.",
    ),
    SourceSpec(
        slug="github-resolving-merge-conflicts-cli",
        title="GitHub Docs: Resolving a merge conflict using the command line",
        category="branching_merging",
        url="https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/addressing-merge-conflicts/resolving-a-merge-conflict-using-the-command-line",
        description="Official GitHub guide for resolving merge conflicts locally via CLI.",
    ),
    # C. Git Push and Pull Errors
    SourceSpec(
        slug="git-push",
        title="git-push Reference",
        category="push_pull_errors",
        url="https://git-scm.com/docs/git-push",
        description="Official Git manual for git push, refspecs, upstream tracking (-u), and force-with-lease.",
    ),
    SourceSpec(
        slug="git-pull",
        title="git-pull Reference",
        category="push_pull_errors",
        url="https://git-scm.com/docs/git-pull",
        description="Official Git manual for git pull: fetching and integrating remote changes via merge or rebase.",
    ),
    SourceSpec(
        slug="git-fetch",
        title="git-fetch Reference",
        category="push_pull_errors",
        url="https://git-scm.com/docs/git-fetch",
        description="Official Git manual for git fetch: downloading objects and refs without modifying working branch.",
    ),
    SourceSpec(
        slug="git-remote",
        title="git-remote Reference",
        category="push_pull_errors",
        url="https://git-scm.com/docs/git-remote",
        description="Official Git manual for managing tracked remote repositories (add, set-url, remove, show).",
    ),
    SourceSpec(
        slug="progit-working-with-remotes",
        title="Pro Git: Working with Remotes",
        category="push_pull_errors",
        url="https://git-scm.com/book/en/v2/Git-Basics-Working-with-Remotes",
        description="Pro Git chapter covering remotes, fetching, pulling, pushing, and inspecting remotes.",
    ),
    SourceSpec(
        slug="github-non-fast-forward-errors",
        title="GitHub Docs: Dealing with non-fast-forward errors",
        category="push_pull_errors",
        url="https://docs.github.com/en/get-started/using-git/dealing-with-non-fast-forward-errors",
        description="Official GitHub guide explaining rejected non-fast-forward pushes and how to integrate remote changes.",
    ),
    SourceSpec(
        slug="github-pushing-commits-to-remote",
        title="GitHub Docs: Pushing commits to a remote repository",
        category="push_pull_errors",
        url="https://docs.github.com/en/get-started/using-git/pushing-commits-to-a-remote-repository",
        description="Official GitHub guide on pushing commits, setting upstream branches, and resolving non-fast-forward rejections.",
    ),
    SourceSpec(
        slug="github-troubleshooting-connectivity",
        title="GitHub Docs: Troubleshooting connectivity problems",
        category="push_pull_errors",
        url="https://docs.github.com/en/get-started/using-git/troubleshooting-connectivity-problems",
        description="Official GitHub troubleshooting guide for HTTPS/SSH connectivity and RPC/timeout errors.",
    ),
    # D. Git Authentication and SSH
    SourceSpec(
        slug="github-about-ssh",
        title="GitHub Docs: About SSH",
        category="authentication_ssh",
        url="https://docs.github.com/en/authentication/connecting-to-github-with-ssh/about-ssh",
        description="Official GitHub overview of SSH key authentication and SSH agent usage.",
    ),
    SourceSpec(
        slug="github-generating-ssh-key",
        title="GitHub Docs: Generating a new SSH key and adding it to the ssh-agent",
        category="authentication_ssh",
        url="https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent",
        description="Official step-by-step instructions to generate Ed25519 SSH keys and register them with ssh-agent.",
    ),
    SourceSpec(
        slug="github-adding-ssh-key",
        title="GitHub Docs: Adding a new SSH key to your GitHub account",
        category="authentication_ssh",
        url="https://docs.github.com/en/authentication/connecting-to-github-with-ssh/adding-a-new-ssh-key-to-your-github-account",
        description="Official guide to adding a public SSH key to GitHub account settings.",
    ),
    SourceSpec(
        slug="github-testing-ssh-connection",
        title="GitHub Docs: Testing your SSH connection",
        category="authentication_ssh",
        url="https://docs.github.com/en/authentication/connecting-to-github-with-ssh/testing-your-ssh-connection",
        description="Official guide to verifying SSH connectivity with ssh -T git@github.com.",
    ),
    SourceSpec(
        slug="github-permission-denied-publickey",
        title="GitHub Docs: Error Permission denied (publickey)",
        category="authentication_ssh",
        url="https://docs.github.com/en/authentication/troubleshooting-ssh/error-permission-denied-publickey",
        description="Official troubleshooting guide for Permission denied (publickey) SSH errors.",
    ),
    SourceSpec(
        slug="github-personal-access-tokens",
        title="GitHub Docs: Managing your personal access tokens",
        category="authentication_ssh",
        url="https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens",
        description="Official guide on fine-grained and classic Personal Access Tokens for HTTPS Git authentication.",
    ),
    SourceSpec(
        slug="github-caching-credentials",
        title="GitHub Docs: Caching your GitHub credentials in Git",
        category="authentication_ssh",
        url="https://docs.github.com/en/get-started/git-basics/caching-your-github-credentials-in-git",
        description="Official guide on Git Credential Manager and HTTPS credential caching.",
    ),
    # E. GitHub Repository Management
    SourceSpec(
        slug="github-creating-new-repository",
        title="GitHub Docs: Creating a new repository",
        category="github_repositories",
        url="https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository",
        description="Official guide to creating repositories, visibility settings, and initializing README/gitignore.",
    ),
    SourceSpec(
        slug="github-fork-a-repo",
        title="GitHub Docs: Fork a repository",
        category="github_repositories",
        url="https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/working-with-forks/fork-a-repo",
        description="Official guide to forking repositories, cloning forks, and configuring upstream remotes.",
    ),
    SourceSpec(
        slug="github-managing-remote-repositories",
        title="GitHub Docs: Managing remote repositories",
        category="github_repositories",
        url="https://docs.github.com/en/get-started/git-basics/managing-remote-repositories",
        description="Official guide to adding, renaming, removing, and updating remote origin URLs.",
    ),
    SourceSpec(
        slug="github-about-pull-requests",
        title="GitHub Docs: About pull requests",
        category="github_repositories",
        url="https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests",
        description="Official guide explaining pull request workflows, draft PRs, reviews, and merging.",
    ),
    SourceSpec(
        slug="github-protected-branches",
        title="GitHub Docs: About protected branches",
        category="github_repositories",
        url="https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches",
        description="Official guide on branch protection rules, status checks, required reviews, and push restrictions.",
    ),
    # F. Git Advanced Operations
    SourceSpec(
        slug="git-reset",
        title="git-reset Reference",
        category="advanced_git",
        url="https://git-scm.com/docs/git-reset",
        description="Official Git manual for git reset (--soft, --mixed, --hard) and unstaging files.",
    ),
    SourceSpec(
        slug="git-revert",
        title="git-revert Reference",
        category="advanced_git",
        url="https://git-scm.com/docs/git-revert",
        description="Official Git manual for git revert: safely undoing commits by creating new inverse commits.",
    ),
    SourceSpec(
        slug="git-rebase",
        title="git-rebase Reference",
        category="advanced_git",
        url="https://git-scm.com/docs/git-rebase",
        description="Official Git manual for git rebase, interactive rebasing (-i), --continue, and --abort.",
    ),
    SourceSpec(
        slug="git-stash",
        title="git-stash Reference",
        category="advanced_git",
        url="https://git-scm.com/docs/git-stash",
        description="Official Git manual for git stash (push, pop, apply, list, drop) to temporarily shelve dirty changes.",
    ),
    SourceSpec(
        slug="git-cherry-pick",
        title="git-cherry-pick Reference",
        category="advanced_git",
        url="https://git-scm.com/docs/git-cherry-pick",
        description="Official Git manual for applying specific commits from another branch.",
    ),
    SourceSpec(
        slug="git-reflog",
        title="git-reflog Reference",
        category="advanced_git",
        url="https://git-scm.com/docs/git-reflog",
        description="Official Git manual for git reflog: inspecting reference logs to recover lost commits.",
    ),
    SourceSpec(
        slug="progit-reset-demystified",
        title="Pro Git: Reset Demystified",
        category="advanced_git",
        url="https://git-scm.com/book/en/v2/Git-Tools-Reset-Demystified",
        description="Pro Git deep dive into HEAD, Index, Working Directory, and how soft/mixed/hard reset affect each.",
    ),
    SourceSpec(
        slug="progit-undoing-things",
        title="Pro Git: Undoing Things",
        category="advanced_git",
        url="https://git-scm.com/book/en/v2/Git-Basics-Undoing-Things",
        description="Pro Git guide on git commit --amend, unstaging files, and unmodifying modified files.",
    ),
    SourceSpec(
        slug="github-removing-sensitive-data",
        title="GitHub Docs: Removing sensitive data from a repository",
        category="advanced_git",
        url="https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository",
        description="Official GitHub guide using git filter-repo and BFG Repo-Cleaner to purge files/secrets from history.",
    ),
    SourceSpec(
        slug="github-managing-large-files",
        title="GitHub Docs: About large files on GitHub",
        category="advanced_git",
        url="https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github",
        description="Official GitHub guide on 50 MB / 100 MB file limits, Git LFS, and removing large files from history.",
    ),
    # G. GitHub Actions
    SourceSpec(
        slug="github-actions-understanding",
        title="GitHub Docs: Understanding GitHub Actions",
        category="github_actions",
        url="https://docs.github.com/en/actions/about-github-actions/understanding-github-actions",
        description="Official GitHub Actions overview covering workflows, events, jobs, steps, actions, and runners.",
    ),
    SourceSpec(
        slug="github-actions-quickstart",
        title="GitHub Docs: Quickstart for GitHub Actions",
        category="github_actions",
        url="https://docs.github.com/en/actions/writing-workflows/quickstart",
        description="Official GitHub Actions quickstart showing .github/workflows YAML files and run inspection.",
    ),
    SourceSpec(
        slug="github-actions-workflow-syntax",
        title="GitHub Docs: Workflow syntax for GitHub Actions",
        category="github_actions",
        url="https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions",
        description="Official GitHub Actions YAML reference for on, jobs, runs-on, steps, uses, run, env, and permissions.",
    ),
    SourceSpec(
        slug="github-actions-events-triggers",
        title="GitHub Docs: Events that trigger workflows",
        category="github_actions",
        url="https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows",
        description="Official reference on push, pull_request, workflow_dispatch, schedule, and trigger filters.",
    ),
    SourceSpec(
        slug="github-actions-variables",
        title="GitHub Docs: Store information in variables",
        category="github_actions",
        url="https://docs.github.com/en/actions/writing-workflows/choosing-what-your-workflow-does/store-information-in-variables",
        description="Official guide to environment variables, env context, and default GitHub Actions variables.",
    ),
    SourceSpec(
        slug="github-actions-secrets",
        title="GitHub Docs: Using secrets in GitHub Actions",
        category="github_actions",
        url="https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions",
        description="Official guide to creating and accessing encrypted secrets in GitHub Actions workflows.",
    ),
    # H. Common Git Errors (Official GitHub & Git troubleshooting pages)
    SourceSpec(
        slug="github-configuring-line-endings",
        title="GitHub Docs: Configuring Git to handle line endings",
        category="common_errors",
        url="https://docs.github.com/en/get-started/getting-started-with-git/configuring-git-to-handle-line-endings",
        description="Official guide explaining core.autocrlf, .gitattributes, and warning: LF will be replaced by CRLF.",
    ),
    SourceSpec(
        slug="github-why-always-asking-password",
        title="GitHub Docs: Why is Git always asking for my password?",
        category="common_errors",
        url="https://docs.github.com/en/get-started/using-git/why-is-git-always-asking-for-my-password",
        description="Official troubleshooting guide for repeated HTTPS authentication prompts and Authentication failed.",
    ),
    SourceSpec(
        slug="github-error-failed-to-push-refs",
        title="GitHub Docs: Dealing with non-fast-forward and push ref errors",
        category="common_errors",
        url="https://docs.github.com/en/get-started/using-git/dealing-with-non-fast-forward-errors",
        description="Official guide addressing error: failed to push some refs and rejected non-fast-forward pushes.",
    ),
    SourceSpec(
        slug="github-error-repository-not-found",
        title="GitHub Docs: Error Repository not found",
        category="common_errors",
        url="https://docs.github.com/en/get-started/using-git/troubleshooting-connectivity-problems",
        description="Official GitHub connectivity and repository access error troubleshooting.",
    ),
]


class _FallbackTextExtractor(HTMLParser):
    """Lightweight HTML-to-text extractor used if BeautifulSoup is unavailable."""

    SKIP_TAGS = {"script", "style", "noscript", "nav", "footer", "header", "svg"}
    BLOCK_TAGS = {
        "p", "div", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6",
        "li", "pre", "code", "blockquote", "tr", "dt", "dd",
    }

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_pre = False
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        if tag == "pre":
            self._in_pre = True
            self._parts.append("\n\n```\n")
        elif tag in {"h1", "h2", "h3", "h4"}:
            level = int(tag[1])
            self._parts.append(f"\n\n{'#' * level} ")
        elif tag == "li":
            self._parts.append("\n- ")
        elif tag in self.BLOCK_TAGS:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if self._skip_depth > 0:
            return
        if tag == "pre":
            self._in_pre = False
            self._parts.append("\n```\n\n")
        elif tag in {"h1", "h2", "h3", "h4", "p"}:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._in_pre:
            self._parts.append(data)
        else:
            cleaned = re.sub(r"[ \t\r\n]+", " ", data)
            if cleaned.strip():
                self._parts.append(cleaned)

    def get_text(self) -> str:
        raw = "".join(self._parts)
        return re.sub(r"\n{3,}", "\n\n", raw).strip()


def _extract_with_bs4(html: str, url: str) -> str:
    """Extract clean markdown-formatted content using BeautifulSoup."""
    from bs4 import BeautifulSoup, Tag

    soup = BeautifulSoup(html, "html.parser")

    # Remove non-content elements
    for selector in [
        "script", "style", "noscript", "svg", "nav", "header", "footer",
        "aside", "[role='navigation']", "[role='banner']", "[role='contentinfo']",
        ".sidebar", "#sidebar", "#header", "#footer", "#masthead",
        ".cookie-banner", ".breadcrumbs", ".toc", "#toc",
    ]:
        for node in soup.select(selector):
            node.decompose()

    # Locate main article container depending on site
    main: Tag | None = None
    if "git-scm.com" in url:
        main = soup.select_one("#main") or soup.select_one("div.man-page") or soup.select_one("main")
    elif "docs.github.com" in url:
        main = (
            soup.select_one("article")
            or soup.select_one("[data-testid='article-contents']")
            or soup.select_one("main")
        )
    if main is None:
        main = soup.body or soup

    lines: list[str] = []

    def _walk(node: Tag) -> None:
        for child in node.children:
            if not isinstance(child, Tag):
                continue
            name = child.name.lower()
            if name in {"h1", "h2", "h3", "h4", "h5", "h6"}:
                text = " ".join(child.get_text(" ", strip=True).split())
                if text:
                    lines.append(f"\n{'#' * int(name[1])} {text}\n")
            elif name == "pre":
                code = child.get_text("\n", strip=False).strip("\n")
                if code.strip():
                    lines.append(f"\n```bash\n{code}\n```\n")
            elif name in {"ul", "ol"}:
                for idx, li in enumerate(child.find_all("li", recursive=False), start=1):
                    text = " ".join(li.get_text(" ", strip=True).split())
                    if text:
                        prefix = f"{idx}." if name == "ol" else "-"
                        lines.append(f"{prefix} {text}")
                lines.append("")
            elif name in {"p", "dt", "dd", "blockquote"}:
                text = " ".join(child.get_text(" ", strip=True).split())
                if text:
                    prefix = "> " if name == "blockquote" else ""
                    lines.append(f"{prefix}{text}\n")
            elif name in {"table"}:
                for tr in child.find_all("tr"):
                    cells = [" ".join(c.get_text(" ", strip=True).split()) for c in tr.find_all(["th", "td"])]
                    if any(cells):
                        lines.append("| " + " | ".join(cells) + " |")
                lines.append("")
            else:
                _walk(child)

    _walk(main)
    body = "\n".join(lines)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()

    if len(body) < 200:
        # Fallback to plain block text extraction from main
        body = re.sub(r"\n{3,}", "\n\n", main.get_text("\n", strip=True)).strip()
    return body


def html_to_markdown(html: str, url: str) -> str:
    """Convert fetched HTML documentation into clean Markdown."""
    try:
        return _extract_with_bs4(html, url)
    except ImportError:
        extractor = _FallbackTextExtractor()
        extractor.feed(html)
        return extractor.get_text()


def fetch_url(url: str, timeout: int = 25) -> str:
    """Fetch a single URL with a polite User-Agent."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "GitGuide-DocCollector/1.0 (+educational-rag-builder)",
            "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.read().decode(charset, errors="replace")


def write_markdown_doc(spec: SourceSpec, body: str, retrieved_at: str) -> Path:
    """Write normalized Markdown file with structured metadata header."""
    out_dir = KB_ROOT / spec.category
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{spec.slug}.md"

    content = (
        f"---\n"
        f"title: \"{spec.title}\"\n"
        f"source_url: \"{spec.url}\"\n"
        f"category: \"{spec.category}\"\n"
        f"format: \"markdown\"\n"
        f"retrieved_at: \"{retrieved_at}\"\n"
        f"description: \"{spec.description}\"\n"
        f"---\n\n"
        f"# {spec.title}\n\n"
        f"> **Official Source:** {spec.url}\n"
        f"> **Category:** `{spec.category}`\n\n"
        f"{body.strip()}\n"
    )
    out_path.write_text(content, encoding="utf-8")
    return out_path


def collect_all(sources: Iterable[SourceSpec] = SOURCES) -> list[dict]:
    """Download, normalize, and manifest all configured official sources."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    retrieved_at = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    manifest_entries: list[dict] = []

    for spec in sources:
        logger.info("Fetching [%s] %s", spec.category, spec.url)
        try:
            html = fetch_url(spec.url)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            logger.warning("Failed to fetch %s: %s", spec.url, exc)
            continue

        raw_path = RAW_DIR / f"{spec.category}__{spec.slug}.html"
        raw_path.write_text(html, encoding="utf-8")

        md_body = html_to_markdown(html, spec.url)
        if len(md_body.strip()) < 150:
            logger.warning("Extracted content too short (%d chars) for %s", len(md_body), spec.url)
            continue

        md_path = write_markdown_doc(spec, md_body, retrieved_at)
        entry = {
            **asdict(spec),
            "file_format": "html -> markdown",
            "retrieved_at": retrieved_at,
            "raw_file": str(raw_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
            "normalized_file": str(md_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
            "char_count": len(md_body),
        }
        manifest_entries.append(entry)
        time.sleep(0.25)

    MANIFEST_JSON.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_JSON.write_text(json.dumps(manifest_entries, indent=2), encoding="utf-8")

    # Write human-readable manifest
    md_lines = [
        "# GitGuide Knowledge Base Source Manifest",
        "",
        f"Generated: `{retrieved_at}` | Total Documents: `{len(manifest_entries)}`",
        "",
        "| Document | Category | Format | Retrieved | Source URL | Description |",
        "|---|---|---|---|---|---|",
    ]
    for item in manifest_entries:
        md_lines.append(
            f"| [{item['title']}](../../{item['normalized_file']}) "
            f"| `{item['category']}` "
            f"| {item['file_format']} "
            f"| {item['retrieved_at']} "
            f"| {item['url']} "
            f"| {item['description']} |"
        )
    MANIFEST_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    logger.info("Collected %d official documents into %s", len(manifest_entries), KB_ROOT)
    return manifest_entries


if __name__ == "__main__":
    collect_all()
