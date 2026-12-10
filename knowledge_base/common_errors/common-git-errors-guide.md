---
title: "Common Git & GitHub Error Messages Reference"
source_url: "https://git-scm.com/docs"
category: "common_errors"
format: "markdown"
retrieved_at: "2026-12-09"
description: "Reference guide for common Git and GitHub error messages, root causes, safe resolutions, and verification commands grounded in official Git and GitHub docs."
---

# Common Git & GitHub Error Messages Reference

> **Official Sources:** https://git-scm.com/docs and https://docs.github.com/en/get-started
> **Category:** `common_errors`

---

## 1. `fatal: not a git repository (or any of the parent directories): .git`
- **Official Docs:** https://git-scm.com/docs/git-init and https://git-scm.com/docs/git-status
- **Cause:** You ran a Git command outside a Git working tree (no `.git` directory in the current folder or any parent folder).
- **Solution:**
  1. Check your current working directory with `pwd` (or `Get-Location` in PowerShell) and `cd` into your repository folder.
  2. If this is a brand-new project that has not been initialized yet, run:
     ```bash
     git init
     ```
- **Verification:** Run `git status` — it should report the current branch instead of `fatal: not a git repository`.

---

## 2. `fatal: refusing to merge unrelated histories`
- **Official Docs:** https://git-scm.com/docs/git-merge
- **Cause:** You attempted to `git merge` or `git pull` between two branches/repositories that were initialized independently and share no common base commit (common when creating a repo locally with `git init` and creating a remote repo on GitHub initialized with a `README.md` or `.gitignore`).
- **Solution:**
  - If you intentionally want to combine both histories:
    ```bash
    git pull origin main --allow-unrelated-histories
    ```
    Or with `git merge`:
    ```bash
    git merge <branch> --allow-unrelated-histories
    ```
  - Resolve any conflicting files (such as `README.md`), stage with `git add <file>`, and run `git commit`.
- **Verification:** Run `git log --oneline -n 5` and `git status` to verify a clean merge commit.

---

## 3. `error: failed to push some refs` / `! [rejected] main -> main (non-fast-forward)`
- **Official Docs:** https://docs.github.com/en/get-started/using-git/dealing-with-non-fast-forward-errors and https://git-scm.com/docs/git-push
- **Cause:** The remote branch contains commits that do not exist in your local branch, so Git prevents overwriting remote history.
- **Recommended Solution (Safe):**
  1. Fetch and integrate remote commits first:
     ```bash
     git pull origin <branch>
     ```
     Or to replay your local commits cleanly on top of remote commits:
     ```bash
     git pull --rebase origin <branch>
     ```
  2. Resolve any merge conflicts if prompted, then push:
     ```bash
     git push origin <branch>
     ```
- **Risk Warning:** Avoid `git push --force` on shared branches because it overwrites collaborators' commits. If you intentionally rewrote your own feature branch, prefer `git push --force-with-lease` which aborts if the remote updated unexpectedly.
- **Verification:** Run `git status` (`Your branch is up to date with 'origin/<branch>'`).

---

## 4. `fatal: Authentication failed` (HTTPS)
- **Official Docs:** https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens and https://docs.github.com/en/get-started/git-basics/caching-your-github-credentials-in-git
- **Cause:** GitHub does not accept account passwords for HTTPS Git operations; credentials may be missing, expired, lacking required `repo` scope, or cached with an old token.
- **Solution:**
  1. Generate a fine-grained or classic Personal Access Token (PAT) in GitHub Settings → Developer settings → Personal access tokens.
  2. Clear stale cached credentials in Git Credential Manager / OS keychain if needed, then re-authenticate using your PAT as the password.
  3. Or configure SSH authentication (`ssh-keygen -t ed25519`) and switch the remote URL with `git remote set-url origin git@github.com:<owner>/<repo>.git`.
- **Verification:** Run `git ls-remote origin` to confirm authenticated connectivity.

---

## 5. `git@github.com: Permission denied (publickey)`
- **Official Docs:** https://docs.github.com/en/authentication/troubleshooting-ssh/error-permission-denied-publickey
- **Cause:** The SSH client did not present a private key matching any public key registered on your GitHub account, `ssh-agent` is not running/loaded, or the remote URL does not use the `git` SSH user.
- **Solution:**
  1. Verify your remote URL starts with `git@github.com:` (`git remote -v`).
  2. Check existing keys (`ls -al ~/.ssh`) or generate a new Ed25519 key:
     ```bash
     ssh-keygen -t ed25519 -C "your_email@example.com"
     ```
  3. Start `ssh-agent` and load your private key:
     ```bash
     eval "$(ssh-agent -s)"
     ssh-add ~/.ssh/id_ed25519
     ```
  4. Add the `.pub` public key to GitHub → Settings → SSH and GPG keys.
- **Verification:** Run `ssh -T git@github.com` (expected: `Hi <username>! You've successfully authenticated...`).

---

## 6. `CONFLICT (content): Merge conflict in <file>`
- **Official Docs:** https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/addressing-merge-conflicts/resolving-a-merge-conflict-using-the-command-line and https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging
- **Cause:** Two branches modified the same lines (or deleted/modified the same file), so Git paused the merge or rebase for manual resolution.
- **Solution:**
  1. List conflicted files: `git status`.
  2. Open each conflicted file and locate conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`).
  3. Edit the file to keep the desired final code and delete all conflict markers.
  4. Stage the resolved file: `git add <file>`.
  5. Complete the operation: `git commit` (for merge) or `git rebase --continue` (for rebase). To cancel safely, run `git merge --abort` or `git rebase --abort`.
- **Verification:** Run `git status` and `git diff --check` to ensure no leftover conflict markers remain.

---

## 7. `error: Your local changes to the following files would be overwritten by checkout/merge`
- **Official Docs:** https://git-scm.com/docs/git-stash and https://git-scm.com/docs/git-switch
- **Cause:** Uncommitted local changes in your working tree overlap with files modified in the target branch or incoming merge.
- **Solution (Safest first):**
  1. **Stash changes temporarily:**
     ```bash
     git stash push -m "WIP before switching"
     git switch <target-branch>
     git stash pop
     ```
  2. **Or commit changes on the current branch:**
     ```bash
     git add <files>
     git commit -m "Save work in progress"
     ```
  3. **Destructive alternative (discards uncommitted edits permanently):** `git restore <file>` (only if you intentionally want to lose local edits).
- **Verification:** Run `git status` to confirm your branch and working tree state.

---

## 8. `fatal: remote origin already exists.`
- **Official Docs:** https://git-scm.com/docs/git-remote and https://docs.github.com/en/get-started/git-basics/managing-remote-repositories
- **Cause:** A remote named `origin` is already configured in `.git/config`, and you ran `git remote add origin <url>`.
- **Solution:**
  1. Inspect existing remotes: `git remote -v`.
  2. Update the existing URL instead of adding a duplicate:
     ```bash
     git remote set-url origin <new-repo-url>
     ```
  3. Or remove and re-add:
     ```bash
     git remote remove origin
     git remote add origin <new-repo-url>
     ```
- **Verification:** Run `git remote -v` to confirm `origin` points to the expected URL.

---

## 9. `error: src refspec main does not match any`
- **Official Docs:** https://git-scm.com/docs/git-push and https://git-scm.com/docs/git-branch
- **Cause:** Either the repository has zero commits yet (so no branch tip exists), or your current local branch has a different name (e.g., `master` instead of `main`).
- **Solution:**
  1. Check current branches and commits: `git status` and `git branch -a`.
  2. If no commits exist yet, stage and commit first:
     ```bash
     git add .
     git commit -m "Initial commit"
     ```
  3. Rename the current branch to `main` if needed, then push with upstream tracking:
     ```bash
     git branch -M main
     git push -u origin main
     ```
- **Verification:** Run `git branch -vv` to confirm `main` tracks `origin/main`.

---

## 10. `error: RPC failed; HTTP 408` / `curl 56` / HTTP buffer timeouts
- **Official Docs:** https://git-scm.com/docs/git-config and https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github
- **Cause:** Large HTTP push payloads, large binary files (>50 MB / >100 MB GitHub limit), or unstable/proxied HTTPS connections timing out during transfer.
- **Solution:**
  1. Check for accidentally staged large files (`git status`, `git rev-list --objects --all`). GitHub rejects files over 100 MB; use `.gitignore` or Git LFS (`git-lfs`).
  2. Increase HTTP post buffer temporarily if pushing legitimate large deltas over HTTPS:
     ```bash
     git config http.postBuffer 524288000
     ```
  3. Switch the remote to SSH (`git remote set-url origin git@github.com:<owner>/<repo>.git`) which avoids HTTP chunking limits.
- **Verification:** Re-run `git push origin <branch>` and confirm transfer completes.

---

## 11. `warning: LF will be replaced by CRLF`
- **Official Docs:** https://docs.github.com/en/get-started/getting-started-with-git/configuring-git-to-handle-line-endings
- **Cause:** Cross-platform line-ending conversion (`core.autocrlf`) is converting LF (`\n`) to CRLF (`\r\n`) or vice versa on checkout/commit.
- **Solution:**
  - On Windows: `git config --global core.autocrlf true`
  - On macOS/Linux: `git config --global core.autocrlf input`
  - Best practice for teams: commit a `.gitattributes` file (`* text=auto`) to enforce consistent line endings repository-wide.
- **Verification:** Run `git config --get core.autocrlf` and `git status`.

