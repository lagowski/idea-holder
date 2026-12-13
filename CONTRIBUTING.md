# Contributing

1. Fork, branch, change.
2. Run `python3 -m pytest -q` and `python3 scripts/scan_private.py`. Both must pass.
3. Keep the CLI standard-library only and SKILL.md under 500 lines.
4. Open a pull request. CI runs the same two checks.

New skills go in `skills/<name>/SKILL.md` with their own tests.
