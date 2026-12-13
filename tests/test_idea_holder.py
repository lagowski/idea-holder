import datetime
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "skills" / "idea-holder" / "scripts" / "idea_holder.py"


def run(tmp_path, *args, env_extra=None, path_extra=None):
    env = {**os.environ, "IDEA_HOLDER_FILE": str(tmp_path / "ideas.json")}
    env.pop("IDEA_HOLDER_NOTIFY_CMD", None)
    if path_extra:
        env["PATH"] = f"{path_extra}{os.pathsep}{env['PATH']}"
    env.update(env_extra or {})
    return subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True, env=env)


def ledger(tmp_path):
    return json.loads((tmp_path / "ideas.json").read_text())


def test_first_run_add_creates_ledger(tmp_path):
    r = run(tmp_path, "add", "First idea", "--where", "somewhere", "--next", "start")
    assert r.returncode == 0 and "added 1" in r.stdout
    assert ledger(tmp_path)[0]["status"] == "new"


def test_init_and_default_path_under_home(tmp_path):
    env = {**os.environ, "HOME": str(tmp_path)}
    env.pop("IDEA_HOLDER_FILE", None)
    r = subprocess.run([sys.executable, str(CLI), "init"], capture_output=True, text=True, env=env)
    assert r.returncode == 0
    assert (tmp_path / ".idea-holder" / "ideas.json").exists()
    r2 = subprocess.run([sys.executable, str(CLI), "init"], capture_output=True, text=True, env=env)
    assert "exists" in r2.stdout


def test_file_flag_overrides_env(tmp_path):
    other = tmp_path / "x" / "o.json"
    r = run(tmp_path, "--file", str(other), "add", "A")
    assert r.returncode == 0 and other.exists() and not (tmp_path / "ideas.json").exists()


def test_ids_increment(tmp_path):
    run(tmp_path, "add", "a")
    run(tmp_path, "add", "b")
    assert [x["id"] for x in ledger(tmp_path)] == [1, 2]


def test_set_updates_and_notes(tmp_path):
    run(tmp_path, "add", "a")
    r = run(tmp_path, "set", "1", "--status", "in_progress", "--where", "acme/app#4", "--note", "started")
    assert r.returncode == 0
    x = ledger(tmp_path)[0]
    assert x["status"] == "in_progress" and x["where"] == "acme/app#4"
    assert x["notes"][0].endswith(": started")


def test_set_can_clear_a_field(tmp_path):
    run(tmp_path, "add", "a", "--next", "step")
    run(tmp_path, "set", "1", "--next", "")
    assert ledger(tmp_path)[0]["next"] == ""


def test_invalid_status_rejected(tmp_path):
    assert run(tmp_path, "add", "a", "--status", "bogus").returncode == 1
    run(tmp_path, "add", "a")
    r = run(tmp_path, "set", "1", "--status", "bogus")
    assert r.returncode == 1 and "invalid status" in r.stderr
    assert ledger(tmp_path)[0]["status"] == "new"


def test_missing_id_nonzero(tmp_path):
    run(tmp_path, "add", "a")
    r = run(tmp_path, "set", "9", "--status", "done")
    assert r.returncode == 1 and "no idea" in r.stderr


def test_list_hides_closed(tmp_path):
    run(tmp_path, "add", "open one")
    run(tmp_path, "add", "closed one")
    run(tmp_path, "set", "2", "--status", "done")
    out = run(tmp_path, "list").stdout
    assert "open one" in out and "closed one" not in out
    assert "closed one" in run(tmp_path, "list", "--all").stdout


def test_list_json(tmp_path):
    run(tmp_path, "add", "a")
    assert json.loads(run(tmp_path, "list", "--json").stdout)[0]["idea"] == "a"


def test_review_finds_stale(tmp_path):
    old = (datetime.date.today() - datetime.timedelta(days=5)).isoformat()
    data = [{"id": 1, "said": old, "idea": "stale", "status": "new", "where": "", "next": "", "checked": old, "notes": []},
            {"id": 2, "said": old, "idea": "fresh", "status": "new", "where": "", "next": "",
             "checked": datetime.date.today().isoformat(), "notes": []}]
    (tmp_path / "ideas.json").write_text(json.dumps(data))
    out = run(tmp_path, "review").stdout
    assert "stale" in out and "fresh" not in out and "1 due" in out
    assert "2 due" in run(tmp_path, "review", "--days", "0").stdout


def test_review_check_uses_gh(tmp_path):
    old = (datetime.date.today() - datetime.timedelta(days=9)).isoformat()
    data = [{"id": 1, "said": old, "idea": "linked", "status": "in_progress", "where": "acme/app#4",
             "next": "", "checked": old, "notes": []}]
    (tmp_path / "ideas.json").write_text(json.dumps(data))
    bindir = tmp_path / "bin"
    bindir.mkdir()
    gh = bindir / "gh"
    gh.write_text("#!/bin/sh\necho MERGED\n")
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    out = run(tmp_path, "review", "--check", path_extra=str(bindir)).stdout
    assert "acme/app#4=pr MERGED" in out


def test_review_check_without_gh_does_not_crash(tmp_path):
    old = (datetime.date.today() - datetime.timedelta(days=9)).isoformat()
    data = [{"id": 1, "said": old, "idea": "linked", "status": "new", "where": "acme/app#4",
             "next": "", "checked": old, "notes": []}]
    (tmp_path / "ideas.json").write_text(json.dumps(data))
    r = run(tmp_path, "review", "--check", env_extra={"PATH": str(tmp_path)})
    assert r.returncode == 0 and "=?" in r.stdout


def test_refs_regex():
    sys.path.insert(0, str(CLI.parent))
    import idea_holder
    assert idea_holder.refs("acme/app#4 and web#7, #84") == [("acme/app", "4"), ("web", "7")]
    assert idea_holder.refs("") == []


def test_digest_plain_and_empty(tmp_path):
    assert "No open ideas" in run(tmp_path, "digest").stdout
    run(tmp_path, "add", "Something to revisit")
    out = run(tmp_path, "digest").stdout
    assert "Something to revisit" in out and "new=1" in out


def test_digest_json(tmp_path):
    run(tmp_path, "add", "a")
    assert len(json.loads(run(tmp_path, "digest", "--json").stdout)["open"]) == 1


def test_digest_notify_cmd(tmp_path):
    run(tmp_path, "add", "Notify me")
    sink = tmp_path / "sink.txt"
    r = run(tmp_path, "digest", env_extra={"IDEA_HOLDER_NOTIFY_CMD": f"tee {sink}"})
    assert r.returncode == 0
    assert "Notify me" in sink.read_text()


def test_digest_notify_failure(tmp_path):
    run(tmp_path, "add", "a")
    assert run(tmp_path, "digest", "--notify-cmd", "false").returncode == 1


def test_corrupt_ledger_clear_error(tmp_path):
    (tmp_path / "ideas.json").write_text("{not json")
    r = run(tmp_path, "list")
    assert r.returncode == 1 and "unreadable" in r.stderr
    (tmp_path / "ideas.json").write_text("")
    assert run(tmp_path, "list").returncode == 0


def test_demo_ledger_valid(tmp_path):
    demo = ROOT / "examples" / "ideas.demo.json"
    data = json.loads(demo.read_text())
    assert {x["status"] for x in data} == {"new", "in_progress", "done", "parked", "invalid"}
    r = run(tmp_path, "--file", str(demo), "list", "--all")
    assert r.returncode == 0 and r.stdout.count("\n") == len(data)


def test_skill_frontmatter():
    text = (ROOT / "skills" / "idea-holder" / "SKILL.md").read_text()
    assert text.startswith("---\n")
    fm = text.split("---\n")[1]
    assert "name: idea-holder" in fm and "description:" in fm
    assert len(text.splitlines()) < 500


def test_manifests_valid():
    plug = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
    mk = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    assert plug["name"] == "idea-holder"
    assert not plug["name"].startswith(("claude-", "anthropic-"))
    assert mk["plugins"][0]["name"] == plug["name"] and mk["owner"]["name"]


def test_long_idea_is_cut_with_an_ellipsis_and_not_silently(tmp_path):
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location("ih", pathlib.Path(__file__).resolve().parents[1] / "skills/idea-holder/scripts/idea_holder.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.cut("short", 10) == "short"
    out = m.cut("x" * 200, 20)
    assert len(out) == 20 and out.endswith("…")
