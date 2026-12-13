#!/usr/bin/env python3
"""Fail if the tree holds secrets or private strings. Patterns live in scripts/private_patterns.txt
(one regex per line; '#' comments) plus built-in secret patterns."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRETS = [r"gh[pousr]_[A-Za-z0-9]{30,}", r"AKIA[0-9A-Z]{16}", r"sk-[A-Za-z0-9_-]{30,}",
           r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"xox[baprs]-[A-Za-z0-9-]{10,}",
           r"[\w.+-]+@[\w-]+\.(?:com|es|net|org|io)\b", r"(?:/home|/Users)/[a-z][\w-]*/", r"/mnt/[a-z]/",
           r"\b(?:\d{1,3}\.){3}\d{1,3}\b"]
ALLOW_LINE = "scan-allow"


def files():
    r = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True)
    names = r.stdout.split() if r.returncode == 0 else [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    return [ROOT / n for n in names]


def main():
    pat_file = ROOT / "scripts" / "private_patterns.txt"
    private = [l.strip() for l in pat_file.read_text().splitlines() if l.strip() and not l.startswith("#")] if pat_file.exists() else []
    rx = [re.compile(p, re.I) for p in private] + [re.compile(p) for p in SECRETS]
    bad = 0
    for f in files():
        if f.suffix in (".png", ".jpg", ".gif") or f.name.startswith("private_patterns") or not f.is_file():
            continue
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for n, line in enumerate(lines, 1):
            if ALLOW_LINE in line:
                continue
            for r in rx:
                m = r.search(line)
                if m:
                    print(f"{f.relative_to(ROOT)}:{n}: matches {r.pattern[:40]!r}")
                    bad += 1
    print(f"scan: {bad} finding(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
