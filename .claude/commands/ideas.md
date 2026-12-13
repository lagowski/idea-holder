---
description: Idea Holder: list pending ideas, add one, or change a stage (/ideas, /ideas add <text>, /ideas set <id> <status> <note>)
allowed-tools: Bash(python3 *)
argument-hint: "[add <idea> | set <id> <status> <note> | all | review]"
---

Use the Idea Holder CLI at `skills/idea-holder/scripts/idea_holder.py` (ledger: `$IDEA_HOLDER_FILE`, else `~/.idea-holder/ideas.json`; run `init` once if the file is missing).

Arguments: `$ARGUMENTS`

- No arguments: run `review --check`, then `list`, and answer with each open idea's stage, where it is tracked and the next step. Say what is stuck and on whom.
- `all`: run `list --all` (includes done).
- `review`: run `review --check` and `digest`.
- `add <text>`: run `add "<text>" --where "<tab or repo#N>" --next "<step>"` (ask for `--where` only if it is not obvious).
- `set <id> <status> <note>`: run `set <id> --status <new|in_progress|done|parked|invalid> --note "<note>"`.

Never delete an idea: close it as done or invalid.
