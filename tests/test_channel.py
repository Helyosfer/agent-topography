import re
import subprocess
import sys
import time

import channel as ch
import pytest
from conftest import ROOT, git

CONFIGS = [ROOT / "topography.toml", *sorted((ROOT / "examples").glob("*.toml"))]


# ── config, templates, setup ──

@pytest.mark.parametrize("path", CONFIGS, ids=lambda p: p.name)
def test_shipped_configs_render_without_leftover_fields(path):
    for target, text in ch.render(ch.load_config(path)).items():
        assert "{{" not in text, target


def test_both_languages_have_the_same_templates_and_fields():
    def fields(language):
        base = ROOT / "templates" / language
        return {p.relative_to(base).as_posix(): set(re.findall(r"\{\{\w+\}\}", p.read_text(encoding="utf-8")))
                for p in base.rglob("*.md")}
    assert fields("en") == fields("tr")


def test_setup_refresh_keeps_a_hand_edited_file_and_rewrites_a_generated_one(env):
    readme = ch.channel_dir(env.c) / "README.md"
    mine = ch.lane_dir(env.c, "codex", "instructions")
    readme.write_text(ch.N(env.c)["marker"] + "\nstale\n", encoding="utf-8")
    mine.write_text("my own rules\n", encoding="utf-8")
    assert env.topo("setup", "--refresh").returncode == 0
    assert "stale" not in readme.read_text(encoding="utf-8")
    assert mine.read_text(encoding="utf-8") == "my own rules\n"


def test_generated_commands_name_an_interpreter_that_exists(monkeypatch):
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/python3" if name == "python3" else None)
    assert ch.tool_command("channel").startswith("python3 ")


@pytest.mark.parametrize("command", [["stop"], ["resume"], ["watch"], ["lock", "status"], ["reclaim", "--lane", "codex"],
                                     ["request", "--lane", "codex", "--name", "x", "--title", "x"]], ids=lambda c: c[0])
def test_a_command_before_setup_explains_itself_instead_of_crashing(make, command):
    out = make(setup=False).topo(*command)
    assert out.returncode == 1
    assert "setup" in out.stdout + out.stderr
    assert "Traceback" not in out.stderr


# ── request IDs ──

@pytest.mark.parametrize("name, slug", [("Claude Code", "claude-code"), ("GPT-6.2 Sol", "gpt-6-2-sol"), ("Işık Çağrı", "isik-cagri")])
def test_the_senders_name_becomes_a_valid_id(make, name, slug):
    env = make(coordinator=name)
    assert re.fullmatch(rf"\d{{8}}-\d{{4}}-{slug}-job", env.request().stem)


def test_the_coordinators_own_request_has_no_cc_line_and_a_lanes_has(make):
    env = make(coordinator="Claude Code")
    assert "Cc:" not in env.request(name="own").read_text(encoding="utf-8")
    assert "Cc: Claude Code" in env.request(name="other", sender="codex").read_text(encoding="utf-8")


def test_an_id_is_unique_across_lanes_and_reclaimed_work(env):
    ids = {env.request("codex").stem, env.request("mini").stem}
    assert env.topo("reclaim", "--lane", "codex", "--force").returncode == 0
    ids.add(env.request("codex").stem)
    assert len(ids) == 3


def test_the_queue_limit_refuses_a_third_request(env):
    env.request(name="a"), env.request(name="b")
    out = env.topo("request", "--lane", "codex", "--name", "c", "--title", "x")
    assert out.returncode == 1 and "limit 2" in out.stdout


# ── stalled lanes ──

@pytest.mark.parametrize("text", ["20260101-0000-claude-rate-limit working", "20260101-0000-claude-fix-stopped-bot working"])
def test_a_stalled_lane_is_reported_whatever_its_request_is_called(env, text):
    env.request()
    env.heartbeat("codex", text, minutes_ago=90)
    assert "⚠" in env.topo("status").stdout
    assert env.topo("watch", "--hours", "0.001").returncode == 2


@pytest.mark.parametrize("text", ["limit 91% · resets 19:40", "stopped · STOP", "not started", "durdu · DUR", "henuz baslamadi"])
def test_a_deliberately_quiet_lane_is_not_stalled(env, text):
    env.request()
    env.heartbeat("codex", text, minutes_ago=90)
    assert "⚠" not in env.topo("status").stdout


# ── watch and reclaim by ID ──

def test_watching_an_id_ignores_the_result_of_its_numbered_sibling(env):
    first, second = env.request().stem, env.request().stem
    assert second == f"{first}-2"
    env.result("codex", second)
    assert env.topo("watch", "--id", first, "--hours", "0.0001", "--interval", "1").returncode == 1


def test_reclaiming_an_id_leaves_its_numbered_sibling(env):
    first, second = env.request(), env.request()
    env.topo("reclaim", "--lane", "codex", "--force", "--id", first.stem)
    assert not first.exists() and second.exists()


# ── prerequisites and order ──

def root(env):
    return ch.channel_dir(env.c)


def test_a_prerequisite_is_not_met_by_a_similarly_named_request(env):
    env.result("codex", "20260101-0000-claude-login-2")
    text = "- Prerequisite: 20260101-0000-claude-login DONE\n"
    assert ch.prerequisite_holds(root(env), "en", text) == (False, "20260101-0000-claude-login")
    env.result("codex", "20260101-0000-claude-login", "PARTIAL")
    assert not ch.prerequisite_holds(root(env), "en", text)[0]
    env.result("codex", "20260101-0000-claude-login")
    assert ch.prerequisite_holds(root(env), "en", text)[0]


def test_the_next_request_is_the_urgent_one_whose_prerequisite_holds(env):
    env.request(name="a-blocked", priority="urgent", after="20260101-0000-claude-never")
    env.request(name="b-normal")
    urgent = env.request(name="c-urgent", priority="urgent")
    assert ch.next_request(root(env), "en", "codex") == (urgent, ["20260101-0000-claude-never"])


# ── lock ──

def test_the_lock_is_exclusive_and_only_its_owner_releases_it(env):
    assert env.topo("lock", "acquire", "--agent", "codex").returncode == 0
    assert env.topo("lock", "acquire", "--agent", "mini").returncode == 1
    assert env.topo("lock", "release", "--agent", "mini").returncode == 1
    assert env.topo("lock", "release", "--agent", "codex").returncode == 0


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux cuts process names at 15 characters")
def test_the_lock_sees_a_process_whose_name_is_longer_than_15_characters(make):
    env = make(pattern="^UnrealEditor-Cmd$")
    program = env.base / "UnrealEditor-Cmd"
    program.write_text(f"#!{sys.executable}\nimport time\ntime.sleep(60)\n", encoding="utf-8")
    program.chmod(0o755)
    p = subprocess.Popen([str(program)])
    try:
        time.sleep(0.5)
        out = env.topo("lock", "acquire", "--agent", "codex")
        assert out.returncode == 1 and "UnrealEditor-Cmd" in out.stdout
    finally:
        p.kill()
        p.wait()


# ── doctor ──

def test_doctor_finds_the_hook_from_a_worktree(env):
    git(env.repo, "worktree", "add", "-q", str(env.base / "wt"))
    env.config.write_text(env.config.read_text(encoding="utf-8").replace("/repo\"", "/wt\""), encoding="utf-8")
    assert env.run("guard.py", "install").returncode == 0
    assert "hook installed" in env.topo("doctor").stdout


def test_doctor_does_not_trust_a_hook_git_will_never_run(env):
    env.run("guard.py", "install")
    git(env.repo, "config", "core.hooksPath", ".husky")
    assert "hook not installed" in env.topo("doctor").stdout
