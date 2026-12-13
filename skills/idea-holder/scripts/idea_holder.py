#!/usr/bin/env python3
"""Idea Holder: keep every idea with its stage, so none gets forgotten.

Ledger: JSON file. Path order: --file, env IDEA_HOLDER_FILE, ~/.idea-holder/ideas.json.
Statuses: new | in_progress | done | parked | invalid.
Commands: init, add, set, list, review, digest. Standard library only.
"""
import argparse
import datetime
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile

STATUSES = ("new", "in_progress", "done", "parked", "invalid")
CLOSED = ("done", "invalid")
REF_RE = re.compile(r"(?<![\w./-])((?:[\w.-]+/)?[\w.-]+)#(\d+)")


class IdeaError(Exception):
    pass


def ledger_path(arg=None):
    return os.path.expanduser(arg or os.environ.get("IDEA_HOLDER_FILE") or "~/.idea-holder/ideas.json")


def today():
    return datetime.date.today()


def load(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        data = json.loads(text) if text.strip() else []
    except (OSError, ValueError) as e:
        raise IdeaError(f"ledger {path} is unreadable: {e}")
    if not isinstance(data, list):
        raise IdeaError(f"ledger {path} must hold a JSON list")
    return data


def save(path, data):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".ideas-", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, path)


def find(data, i):
    for x in data:
        if x["id"] == i:
            return x
    raise IdeaError(f"no idea with id {i}")


def refs(text):
    """Return (repo, number) pairs for 'owner/repo#N' and bare 'repo#N' references."""
    return REF_RE.findall(text or "")


def gh_state(repo, n):
    for kind in ("pr", "issue"):
        try:
            r = subprocess.run(["gh", kind, "view", n, "-R", repo, "--json", "state", "--jq", ".state"],
                               capture_output=True, text=True)
        except OSError:
            return "?"
        if r.returncode == 0:
            return f"{kind} {r.stdout.strip()}"
    return "?"


def is_open(x):
    return x["status"] not in CLOSED


def cut(text, n):
    text = str(text)
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def due(data, days=3):
    return [x for x in data if is_open(x) and (today() - datetime.date.fromisoformat(x["checked"])).days >= days]


def check_status(s):
    if s not in STATUSES:
        raise IdeaError(f"invalid status '{s}' (use one of: {', '.join(STATUSES)})")
    return s


def digest_text(data, days=3):
    openn = [x for x in data if is_open(x)]
    if not openn:
        return "No open ideas."
    counts = ", ".join(f"{k}={sum(1 for x in data if x['status'] == k)}" for k in STATUSES)
    pick = (due(data, days) or openn)[:8]
    lines = [f"Ideas to revisit ({counts})"]
    lines += [f"#{x['id']}: {cut(x['idea'], 90)} ({x['status']}, since {x['said']})" for x in pick]
    return "\n".join(lines)


def build_parser():
    ap = argparse.ArgumentParser(prog="idea-holder", description=__doc__.split("\n")[0])
    ap.add_argument("--file", help="ledger path (default: $IDEA_HOLDER_FILE or ~/.idea-holder/ideas.json)")
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("init", help="create an empty ledger")
    a = sp.add_parser("add", help="add an idea")
    a.add_argument("idea")
    a.add_argument("--where", default="")
    a.add_argument("--next", default="")
    a.add_argument("--status", default="new")
    s = sp.add_parser("set", help="change an idea")
    s.add_argument("id", type=int)
    for k in ("status", "where", "next", "note"):
        s.add_argument(f"--{k}")
    ls = sp.add_parser("list", help="list open ideas (oldest first)")
    ls.add_argument("--all", action="store_true")
    ls.add_argument("--json", action="store_true")
    r = sp.add_parser("review", help="ideas not touched for N days")
    r.add_argument("--check", action="store_true", help="look up linked PR/issue state with gh")
    r.add_argument("--days", type=int, default=3)
    g = sp.add_parser("digest", help="short text of what is due")
    g.add_argument("--days", type=int, default=3)
    g.add_argument("--json", action="store_true")
    g.add_argument("--notify-cmd", help="shell command that receives the digest on stdin (or $IDEA_HOLDER_NOTIFY_CMD)")
    return ap


def main(argv=None, out=None):
    out = out or sys.stdout
    o = build_parser().parse_args(argv)
    path = ledger_path(o.file)

    def p(*a):
        print(*a, file=out)

    data = load(path)
    if o.cmd == "init":
        if os.path.exists(path):
            p(f"ledger exists: {path}")
        else:
            save(path, [])
            p(f"created {path}")
    elif o.cmd == "add":
        check_status(o.status)
        x = {"id": max([i["id"] for i in data] + [0]) + 1, "said": today().isoformat(), "idea": o.idea,
             "status": o.status, "where": o.where, "next": o.next, "checked": today().isoformat(), "notes": []}
        data.append(x)
        save(path, data)
        p("added", x["id"])
    elif o.cmd == "set":
        x = find(data, o.id)
        if o.status:
            check_status(o.status)
        for k in ("status", "where", "next"):
            v = getattr(o, k)
            if v is not None:
                x[k] = v
        if o.note:
            x["notes"].append(f"{today().isoformat()}: {o.note}")
        x["checked"] = today().isoformat()
        save(path, data)
        p("ok", o.id, x["status"])
    elif o.cmd == "list":
        rows = [x for x in data if o.all or is_open(x)]
        if o.json:
            p(json.dumps(rows, ensure_ascii=False, indent=1))
        else:
            for x in rows:
                p(f"#{x['id']:<3}{x['status']:<12}{x['said']} {cut(x['idea'], 110)} | {cut(x['where'], 60)} | next: {cut(x['next'], 90)}")
    elif o.cmd == "review":
        d = due(data, o.days)
        for x in d:
            st = ", ".join(f"{r}#{n}={gh_state(r, n)}" for r, n in refs(x["where"]) if "/" in r) if o.check else ""
            p(f"#{x['id']} {x['status']} (last checked {x['checked']}) {cut(x['idea'], 110)} {st}".rstrip())
        p(f"{len(d)} due")
    elif o.cmd == "digest":
        text = digest_text(data, o.days)
        if o.json:
            text = json.dumps({"open": [x for x in data if is_open(x)], "due": due(data, o.days)}, ensure_ascii=False, indent=1)
        cmd = o.notify_cmd or os.environ.get("IDEA_HOLDER_NOTIFY_CMD")
        if cmd:
            rc = subprocess.run(shlex.split(cmd), input=text, text=True).returncode
            if rc:
                raise IdeaError(f"notify command failed with exit code {rc}")
        else:
            p(text)
    return 0


def run():
    try:
        sys.exit(main())
    except IdeaError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    run()
