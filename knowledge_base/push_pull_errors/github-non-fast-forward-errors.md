---
title: "GitHub Docs: Dealing with non-fast-forward errors"
source_url: "https://docs.github.com/en/get-started/using-git/dealing-with-non-fast-forward-errors"
category: "push_pull_errors"
format: "markdown"
retrieved_at: "2026-12-09"
description: "Official GitHub guide explaining rejected non-fast-forward pushes and how to integrate remote changes."
---

# GitHub Docs: Dealing with non-fast-forward errors

> **Official Source:** https://docs.github.com/en/get-started/using-git/dealing-with-non-fast-forward-errors
> **Category:** `push_pull_errors`

# Dealing with non-fast-forward errors

Sometimes, Git can't make your change to a remote repository without losing commits. When this happens, your push is refused.

If another person has pushed to the same branch as you, Git won't be able to push your changes:

```bash
$ 
git push origin main

> 
To https://github.com/USERNAME/REPOSITORY.git

> 
 ! [rejected]        main -> main (non-fast-forward)

> 
error: failed to push some refs to 
'https://github.com/USERNAME/REPOSITORY.git'

> 
To prevent you from losing 
history
, non-fast-forward updates were rejected

> 
Merge the remote changes (e.g. 
'git pull'
) before pushing again. See the

> 
'Note about fast-forwards'
 section of 
'git push --help'
 
for
 details.
```

You can fix this by fetching and merging the changes made on the remote branch with the changes that you have made locally:

```bash
$ 
git fetch origin

# 
Fetches updates made to an online repository

$ 
git merge origin YOUR_BRANCH_NAME

# 
Merges updates made online with your 
local
 work
```

Or, you can simply use git pull to perform both commands at once:

```bash
$ 
git pull origin YOUR_BRANCH_NAME

# 
Grabs online updates and merges them with your 
local
 work
```
