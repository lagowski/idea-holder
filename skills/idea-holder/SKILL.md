---
name: idea-holder
description: Keeps a ledger of ideas with a status and where each is tracked. Use when the user states an idea ("what if we...", "we could..."), asks which ideas are pending or what happened to one, or when work on an idea changes its stage.
when_to_use: Also when asked to review stale ideas or send a digest of what is due.
allowed-tools: Bash(python3 *)
license: MIT
---

People throw many ideas and forget them. This ledger is the memory. The CLI is `${CLAUDE_SKILL_DIR}/scripts/idea_holder.py` (standard library only).

Ledger: `--file`, else `$IDEA_HOLDER_FILE`, else `~/.idea-holder/ideas.json`. First run: `idea_holder.py init`.

- New idea: `idea_holder.py add "<their words>" --where "<tab or owner/repo#N>" --next "<step>"`. Not every idea needs an issue.
- Stage change: `idea_holder.py set <id> --status in_progress|done|parked|invalid --note "<what happened>"`.
- When asked what is pending: `idea_holder.py review --check` first (reads linked PR/issue state through `gh`, if installed), then `list` (open) or `list --all`. Answer with the stage and where it is tracked.
- Reminder: `idea_holder.py digest` prints what is due. To send it somewhere set `IDEA_HOLDER_NOTIFY_CMD` (receives the text on stdin).
- Statuses: new, in_progress, done, parked (waiting on something, say what), invalid (dropped or the premise was wrong, say why).
- Never delete an idea: close it as done or invalid so the history stays.
