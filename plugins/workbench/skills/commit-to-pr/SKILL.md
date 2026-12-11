---
name: commit-to-pr
description: Use when the user invokes /workbench:commit-to-pr or asks to commit changes and open or update a pull request, including "ship this" or "make a PR for these changes". Not for reviewing code or deciding whether unfinished work should ship.
---

# Commit to PR

Turn uncommitted work (or unpushed commits) into a pull request: survey → branch → stage → commit → push → PR. Requires git, plus an authenticated `gh` for the push and PR.

**This is packaging, not verification.** Don't run tests, builds, linters, or reviews — CI and reviewers own those, and a PR step that runs them is slow and duplicates their work. The one exception is pre-commit hooks, which run on their own. Because nothing here verifies the change, the PR body makes no claims about tests, coverage, or quality; if the user asks you to write "all tests pass", say this step didn't check that and leave it out. When a calling skill (such as `workbench:enhance`) hands you a PR body or verification it actually ran, use that as given — the rule is about not inventing claims, not about stripping evidence someone else produced.

Arguments: `[commit-message]` (use verbatim as the subject), `[base-branch]` (defaults to an existing PR's base or the repo's default branch), `--draft`.

## 1. Survey

Run this read-only check first in the worktree being shipped:

```bash
sh "${CLAUDE_PLUGIN_ROOT}/skills/commit-to-pr/scripts/preflight.sh"
```

On any nonzero exit, stop before changing branches, staging, committing, pushing or touching a PR. Report the error and use `git status` to explain any pending operation or conflicts. Leave recovery to the user, even if all conflicts are staged or only a push remains. Resume with a fresh survey once the operation is finished.

```bash
git status --porcelain=v1 --branch
git diff --stat; git diff --staged --stat
git log --no-merges -20 --format='%s'
git log -1 --format='%b'
git remote
```

Twenty subjects, because conventions vary and a short sample misleads; the last body shows whether the repo uses trailers.

Stop on detached HEAD and ask where the work should live. With no remote, skip GitHub lookups and steps 5–6. If there are edits, branch and commit them, then report that there's nowhere to push.

Identify the push remote and target repository, especially for forks. Resolve the default with `gh repo view <owner/repo> --json defaultBranchRef -q .defaultBranchRef.name`. Check for an existing PR before pushing:

```bash
gh pr list --repo <owner/repo> --state open --head <branch> --json number,url,headRepositoryOwner,headRepository,baseRefName,title,body
```

Match the exact source repository as well as the branch. Preserve a matching PR's base, including a stack parent. Resolve ambiguous matches or a conflicting requested base before pushing. A failed lookup leaves PR status unknown. Retry or report the error.

Compare against the target's up-to-date remote base ref (e.g. `origin/develop`) using `git log <base-ref>..HEAD` and `git diff <base-ref>...HEAD`. A clean branch synced with its upstream may still need a PR. If there are no intended edits or branch changes, stop. For commits alone, **still apply the branch rules**, then skip staging and committing.

## 2. Branch

- **On the default or target base branch:** create a branch before staging or pushing. Leave any existing local commits intact.
- **On an auto-generated name** (`adoring-leakey-5e0704` style) with no upstream or open PR: rename it (`git branch -m`). Keep it if already published.
- **On a meaningful name:** keep it.

Follow the repo's evident naming (e.g. `feat/…`, `fix/…`); otherwise `change/<slug>`, where the slug names the change in 2–5 kebab words. Leave `claude/` and `codex/` prefixes alone.

## 3. Stage deliberately

Read the actual diff, not just `--stat` — you need it for the message, and it's how you notice changes that belong to other work.

- Stage tracked changes that belong to this unit of work, path by path when not all of them do. Name untracked files explicitly; never bulk-add (`git add .` / `-A`).
- Stage only intended hunks in mixed files. If unrelated changes are already staged, preserve the index and resolve the scope with the user before committing. Check `git diff --cached` before each commit.
- Exclude credentials (`.env*`, private keys, tokens, auth configs), build output, and files over ~1 MB. Flag suspected secrets by path without printing values. If present in the index or outgoing history, stop before publishing. Local history alone cannot establish whether a secret was exposed. Suggest missing ignore rules without adding unrelated commits.

## 4. Commit in the repo's voice

Match the history: conventional `type(scope): …` if that's what recent subjects use, plain imperative prose if that is. Imperative, under ~72 characters, saying what changed rather than which files moved. Add a body only when a reviewer would otherwise ask why. Mirror the repo's trailers — if recent commits carry `Co-Authored-By: Claude …`, include one with this session's model; if the repo never uses trailers, don't add one. Split only genuinely separable work.

If a pre-commit hook rejects the commit, read why and fix it. If it rewrote files, check the rewrite and re-stage only intended hunks before committing again. Never `--no-verify` unless the user asks.

## 5. Push

Check the outgoing commits for unrelated work and suspected secrets, including changes later reverted. Stop if either would ship. Record the final branch, push remote and full intended commit ID (`git rev-parse --verify HEAD`) before deciding whether to push. Keep these values across steps. Push missing commits with `git push -u <remote> <branch>`. If it's rejected as non-fast-forward or blocked by push protection, stop and report. Never force-push unless asked.

## 6. Open or update the PR

Repeat the open PR lookup for the final branch. Prepare any title and body first. Immediately before each create or edit, including retries, run this check with the values saved in step 5, even if you skipped pushing or the push succeeded:

```bash
sh "${CLAUDE_PLUGIN_ROOT}/skills/commit-to-pr/scripts/verify-head.sh" "$remote" "$branch" "$commit"
```

On any nonzero exit, leave the PR untouched and report the reason. A tracking ref can be stale. If the branch moved, fetch and inspect the difference before starting a fresh survey. Never overwrite remote work to make the check pass. This check cannot lock the branch during the GitHub request.

If an open PR matches, compare its title and body with the full branch diff. Use `gh pr edit <url>` only for stale details, preserving reviewer notes and manual edits. After an uncertain creation result, repeat the lookup before retrying.

With no match, use `gh pr create --repo <owner/repo> --base <base> --head <branch>` (for a fork, use `<fork-owner>:<branch>`), with `--draft` if asked and no `--label` (it fails on labels the repo doesn't define). Title: the commit subject, or a summary line for several commits. Pass the body with `--body-file -` from a quoted heredoc (`<<'EOF'`) — an inline `--body` mangles backticks. If the repo's merged PRs have a house shape (`gh pr list --state merged --limit 5 --json body`), match it; otherwise:

```markdown
## What

[What changed and why, 2–6 lines, for someone who hasn't seen the diff.]

## Notes

[Only if a reviewer would otherwise miss something: a decision and the rejected
alternative, something left out on purpose. Drop the section if empty.]

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

## 7. Report

A few lines: branch (and any rename), commit subject(s), anything left unstaged and why, the PR URL. If you stopped early, say where and what's needed to continue — committed-but-unpushed work is safe, and the user should know that.
