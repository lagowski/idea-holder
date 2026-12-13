<p align="center"><img src="assets/banner.svg" alt="Idea Holder" width="100%"></p>

<p align="center"><img src="assets/works-with-claude.svg" alt="Works with Claude Code" width="220"></p>

<p align="center">
<a href="LICENSE"><img alt="license" src="https://img.shields.io/badge/license-MIT-0f766e"></a>
<img alt="python" src="https://img.shields.io/badge/python-3.9%2B-1e1b4b">
<img alt="deps" src="https://img.shields.io/badge/dependencies-none-0f766e">
<img alt="claude code" src="https://img.shields.io/badge/Claude%20Code-skill-b45309">
</p>

A Claude Code skill and tiny CLI that keeps every idea you throw out with a status and the place it is tracked. Ask "what ideas are pending?" and get a straight answer.

## See it work

**In a Claude Code session.** Say an idea in your own words and the skill keeps it with a stage and the place it is tracked. Ask "what ideas are pending?" and you get the list.

<p align="center"><img src="docs/img/session.png" alt="A Claude Code session: an idea is saved, then listed as pending" width="100%"></p>

The first time, Claude Code asks you to allow the skill and `python3` (Allow). The ledger is one file, `~/.idea-holder/ideas.json`.

**On the command line.** The same ledger without Claude:

<p align="center"><img src="docs/img/cli.png" alt="The five commands: init, add, set, list, digest" width="100%"></p>

## Install

```
/plugin marketplace add lagowski/idea-holder
/plugin install idea-holder@lagowski-labs
```

Or use the CLI alone: copy `skills/idea-holder/scripts/idea_holder.py` anywhere. Python 3.9+, standard library only.

## How it works

<p align="center"><img src="assets/flow.svg" alt="idea lifecycle: say it, add, in_progress, done or parked"></p>

An idea lives in one JSON file. Default `~/.idea-holder/ideas.json`; change it with `--file` or `IDEA_HOLDER_FILE`. Writes are atomic.

## 60-second demo

Real output, captured from the CLI ([docs/demo-output.txt](docs/demo-output.txt)):

```
$ idea-holder init
created ~/.idea-holder/ideas.json
$ idea-holder add "Weekly newsletter from release notes" --where acme/newsletter#12 --next "Review the draft"
added 1
$ idea-holder add "Dark mode for the notes app"
added 2
$ idea-holder set 1 --status in_progress --note "prototype started"
ok 1 in_progress
$ idea-holder list
#1  in_progress 2026-12-13 Weekly newsletter from release notes | acme/newsletter#12 | next: Review the draft
#2  new         2026-12-13 Dark mode for the notes app |  | next: 
$ idea-holder digest
Ideas to revisit (new=1, in_progress=1, done=0, parked=0, invalid=0)
#1: Weekly newsletter from release notes (in_progress, since 2026-12-13)
#2: Dark mode for the notes app (new, since 2026-12-13)
```

Try it on the sample data: `python3 skills/idea-holder/scripts/idea_holder.py --file examples/ideas.demo.json list --all`.

## Commands

| Command | What it does |
| --- | --- |
| `init` | Create an empty ledger |
| `add "<idea>" [--where W] [--next N] [--status S]` | Add an idea (default status `new`) |
| `set <id> [--status S] [--where W] [--next N] [--note T]` | Change an idea; `--note` appends a dated note |
| `list [--all] [--json]` | Open ideas, oldest first; `--all` includes closed |
| `review [--check] [--days N]` | Ideas untouched for N days (default 3); `--check` reads linked `owner/repo#N` state through `gh` |
| `digest [--days N] [--json] [--notify-cmd CMD]` | Text of what is due; pipes to `CMD` or `IDEA_HOLDER_NOTIFY_CMD` when set |

Statuses: `new`, `in_progress`, `done`, `parked`, `invalid`. Ideas are never deleted, only closed.

## Why / non-goals

Why: ideas get said in passing and lost. A ledger with a stage and a link is enough to answer "what happened to that one?".
Non-goals: no database, no server, no task management. Notifications are your command, not ours.

## Part of Lagowski Labs

Read the Idea Holder doc on the hub: [hub.labs.lagowski.es/d/idea-holder](https://hub.labs.lagowski.es/d/idea-holder). More skills, pipelines and docs at [labs.lagowski.es](https://labs.lagowski.es) (the labs hub lists this repo in its Skills section).

## Develop

```
python3 -m pytest -q
python3 scripts/scan_private.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md). MIT licensed.
