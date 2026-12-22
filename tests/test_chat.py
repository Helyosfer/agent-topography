"""The simple panel: talking to Codex or Claude, with fake commands in place of the real ones."""
import json
import os
import pathlib
import sys
import time

import agents
import channel as ch
import pytest
from test_ui import KEY, panels  # noqa: F401  (panels is a fixture)

FAKE = pathlib.Path(__file__).with_name("fake_agent.py")


@pytest.fixture
def chat(env, panels, monkeypatch, tmp_path):  # noqa: F811
    monkeypatch.setenv("FAKE_LOG", str(tmp_path / "calls.jsonl"))
    monkeypatch.setattr(agents, "program", lambda tool: [sys.executable, str(FAKE), tool])
    monkeypatch.setattr(agents, "sandbox_problem", lambda: "")
    monkeypatch.setattr(agents, "codex_models", lambda: ["gpt-6-luna"])
    return Chat(env, panels(env), tmp_path / "calls.jsonl")


class Chat:
    def __init__(self, env, panel, log):
        self.env, self.panel, self.log = env, panel, log

    def send(self, text, **over):
        return self.panel.post("/api/chat/send", {"tool": "codex", "effort": "medium", "text": text} | over)

    def get(self, cid):
        return self.panel.get(f"/api/chat?id={cid}")[1]

    def wait(self, cid, state="done"):
        for _ in range(200):
            x = self.get(cid)
            if x["messages"][-1]["state"] == state:
                return x
            time.sleep(0.05)
        raise AssertionError(x)

    def ask(self, text, **over):
        status, data = self.send(text, **over)
        assert status == 200, data
        return self.wait(data["id"])

    @property
    def calls(self):
        return [json.loads(x) for x in self.log.read_text(encoding="utf-8").splitlines()]


def option(call, name):
    """The value after a flag, or the value of a `-c key=value`."""
    if name.startswith("-"):
        return call["args"][call["args"].index(name) + 1]
    return next(a.split("=", 1)[1].strip('"') for a in call["args"] if a.startswith(name + "="))


# ── a conversation ──

@pytest.mark.parametrize("tool", ["codex", "claude", "antigravity"])
def test_an_answer_arrives_with_what_the_agent_did(chat, tool):
    x = chat.ask("add a wind rose", tool=tool)
    assert x["title"] == "add a wind rose" and x["messages"][-1]["tool"] == tool
    mine, answer = x["messages"]
    assert (mine["role"], mine["text"]) == ("user", "add a wind rose")
    assert answer["text"] == f"{tool}: add a wind rose"
    assert answer["files"] == ["free.txt"]


def test_commands_are_shown_without_their_shell_wrapping(chat):
    assert chat.ask("hi")["messages"][-1]["steps"] == [{"kind": "command", "text": "npm test", "ok": True}]


@pytest.mark.parametrize("tool, flag", [("codex", "model_reasoning_effort"), ("claude", "--effort"), ("antigravity", "--effort")])
def test_effort_can_change_with_every_message_and_the_conversation_goes_on(chat, tool, flag):
    x = chat.ask("one", tool=tool, effort="low")
    x = chat.ask("two", id=x["id"], tool=tool, effort="xhigh")
    assert [m["text"] for m in x["messages"] if m["role"] == "user"] == ["one", "two"]
    assert [m["effort"] for m in x["messages"] if m["role"] == "agent"] == ["low", "xhigh"]
    first, second = chat.calls
    assert (option(first, flag), option(second, flag)) == ("low", "xhigh")
    session = "01a29cf0-0520-7713-bd73-091963374511"
    assert session not in first["args"] and session in second["args"]


# ── several agents in one conversation ──

def test_each_message_goes_to_the_agent_it_names(chat):
    x = chat.ask("one", tool="claude")
    chat.ask("two", id=x["id"], tool="codex")
    x = chat.ask("three", id=x["id"], tool="antigravity")
    assert [c["tool"] for c in chat.calls] == ["claude", "codex", "antigravity"]
    assert [m["tool"] for m in x["messages"] if m["role"] == "agent"] == ["claude", "codex", "antigravity"]
    assert chat.panel.get("/api/chats")[1]["chats"][0]["tools"] == ["claude", "codex", "antigravity"]


def test_an_agent_that_joins_is_told_what_was_said_and_changed(chat):
    x = chat.ask("find the bug", tool="codex")
    chat.ask("is Codex right", id=x["id"], tool="claude")
    prompt = chat.calls[-1]["prompt"]
    assert "find the bug" in prompt and "codex: find the bug" in prompt and "free.txt" in prompt
    assert prompt.endswith("is Codex right")
    assert chat.get(x["id"])["messages"][2]["text"] == "is Codex right"   # the page shows only what the user wrote


def test_an_agent_that_comes_back_hears_only_what_is_new_to_it(chat):
    x = chat.ask("first question", tool="codex")
    chat.ask("second question", id=x["id"], tool="claude")
    chat.ask("third question", id=x["id"], tool="codex")
    prompt = chat.calls[-1]["prompt"]
    assert "second question" in prompt and "claude: second question" in prompt
    assert "first question" not in prompt
    chat.ask("fourth question", id=x["id"], tool="codex")
    assert chat.calls[-1]["prompt"] == "fourth question"


def test_what_an_agent_never_got_to_read_is_told_again(chat):
    x = chat.ask("remember this", tool="codex")
    chat.send("crash", id=x["id"], tool="claude")
    chat.wait(x["id"], "failed")
    chat.ask("go on", id=x["id"], tool="claude")
    assert "remember this" in chat.calls[-1]["prompt"]


def test_a_long_conversation_is_handed_over_shortened(chat):
    x = chat.ask("a" * 50_000 + "\nshort", tool="codex")
    chat.ask("hi", id=x["id"], tool="claude")
    assert len(chat.calls[-1]["prompt"]) < 45_000


def test_every_agent_keeps_the_model_it_joined_with(chat):
    x = chat.ask("one", tool="codex", model="gpt-6-luna")
    chat.ask("two", id=x["id"], tool="claude", model="haiku")
    chat.ask("three", id=x["id"], tool="codex", model="something-else")
    first, second, third = chat.calls
    assert option(first, "-m") == option(third, "-m") == "gpt-6-luna" and option(second, "--model") == "haiku"


def test_a_conversation_from_before_goes_on(chat, panels):  # noqa: F811
    x = chat.ask("one", tool="claude", model="haiku")
    file = ch.channel_dir(chat.env.c) / ".chats" / f"{x['id']}.json"
    old = json.loads(file.read_text(encoding="utf-8"))
    old |= {"tool": "claude", "model": "haiku", "session": old["sessions"]["claude"]}
    for k in ("sessions", "models", "seen"):
        del old[k]
    del old["messages"][1]["tool"]
    file.write_text(json.dumps(old), encoding="utf-8")
    panel = panels(chat.env)
    assert panel.get(f"/api/chat?id={x['id']}")[1]["messages"][1]["tool"] == "claude"
    again = Chat(chat.env, panel, chat.log)
    again.ask("two", id=x["id"], tool="claude")
    assert "01a29cf0-0520-7713-bd73-091963374511" in again.calls[-1]["args"] and again.calls[-1]["prompt"] == "two"


def test_conversations_are_listed_newest_first_and_survive_a_restart(chat, panels):  # noqa: F811
    first, second = chat.ask("first")["id"], chat.ask("second")["id"]
    chat.ask("again", id=first)
    listed = panels(chat.env).get("/api/chats")[1]
    assert [x["id"] for x in listed["chats"]] == [first, second]


def test_the_agent_is_told_the_projects_limits_once(chat):
    x = chat.ask("one")
    chat.ask("two", id=x["id"])
    assert "locked.txt" in chat.calls[0]["prompt"] and "locked.txt" not in chat.calls[1]["prompt"]
    assert "locked.txt" not in x["messages"][0]["text"]


def test_files_changed_by_a_command_are_listed_but_not_the_users_own_changes(chat):
    (chat.env.repo / "data" / "x.csv").write_text("changed by the user, not committed")
    (chat.env.repo / "locked.txt").write_text("changed by the user, not committed")
    x = chat.ask("write from the shell")
    assert sorted(x["messages"][-1]["files"]) == ["data/x.csv", "free.txt", "new file.txt"]


# ── only the project folder ──

@pytest.mark.parametrize("again", [False, True])
def test_codex_always_runs_in_its_sandbox(chat, again):
    x = chat.ask("one")
    if again:
        chat.ask("two", id=x["id"])
    call = chat.calls[-1]
    assert option(call, "sandbox_mode") == "workspace-write" and option(call, "approval_policy") == "never"
    assert {"--ignore-user-config", "--ignore-rules"} <= set(call["args"])
    assert pathlib.Path(call["cwd"]).samefile(chat.env.repo)
    assert not any("danger" in a or "bypass" in a for a in call["args"])


@pytest.mark.parametrize("again", [False, True])
def test_claude_runs_restricted_and_its_commands_only_in_a_sandbox(chat, again, monkeypatch):
    x = chat.ask("one", tool="claude")
    if again:
        chat.ask("two", id=x["id"], tool="claude")
    call = chat.calls[-1]
    assert {"--restricted", "--strict-mcp-config"} <= set(call["args"])
    assert option(call, "--permission-prompts") == "none" and option(call, "--permission-mode") == "acceptEdits"
    box = json.loads(option(call, "--settings"))["sandbox"]
    assert box["enabled"] and box["failIfUnavailable"] and box["allowUnsandboxedCommands"] is False
    assert "Bash" in option(call, "--tools")
    monkeypatch.setattr(agents, "sandbox_problem", lambda: "missing")
    chat.ask("three", id=x["id"], tool="claude")
    assert "Bash" not in option(chat.calls[-1], "--tools")


@pytest.mark.parametrize("installed, works, problem", [((), True, "missing"), (("bwrap",), True, "missing"),
                                                       (("bwrap", "socat"), False, "blocked"), (("bwrap", "socat"), True, "")])
def test_claudes_sandbox_is_tried_not_just_looked_for(monkeypatch, installed, works, problem):
    """Ubuntu's AppArmor rules let bubblewrap start but take away what Claude Code's sandbox needs inside it."""
    monkeypatch.setattr(agents.sys, "platform", "linux")
    monkeypatch.setattr(agents.shutil, "which", lambda name: f"/usr/bin/{name}" if name in installed else None)
    monkeypatch.setattr(agents.subprocess, "run", lambda *a, **kw: agents.subprocess.CompletedProcess(a, 0 if works else 1))
    agents.sandbox_problem.cache_clear()
    try:
        assert agents.sandbox_problem() == problem
    finally:
        agents.sandbox_problem.cache_clear()


@pytest.mark.parametrize("again", [False, True])
def test_antigravity_only_edits_files_and_gets_no_shell(chat, again):
    x = chat.ask("one", tool="antigravity")
    if again:
        chat.ask("two", id=x["id"], tool="antigravity")
    call = chat.calls[-1]
    assert "--mode=accept-edits" in call["args"] and "--sandbox" in call["args"]
    # Its sandbox turns itself off where it can't run, so commands are refused whether it runs or not.
    assert {"command(*)", "unsandboxed(*)", "mcp(*)"} <= set(json.loads(option(call, "--settings"))["permissions"]["deny"])
    assert not any("dangerously" in a for a in call["args"])
    assert "--no-server" in call["args"]   # otherwise it may leave a shared server running
    assert not any("one" == a or "two" == a for a in call["args"])
    assert "cannot run shell commands" in chat.calls[0]["prompt"]


def test_a_command_antigravity_was_refused_is_shown_as_failed(chat):
    assert chat.ask("hi", tool="antigravity")["messages"][-1]["steps"] == [{"kind": "command", "text": "npm test", "ok": False}]


def test_antigravitys_command_is_called_agy(monkeypatch):
    monkeypatch.setattr(agents.shutil, "which", lambda name: f"/bin/{name}" if name == "agy" else None)
    assert agents.program("antigravity") == ["/bin/agy"]
    assert agents.program("codex") is None


def test_api_keys_never_reach_an_agent(chat, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("CHANNEL_WORKER_KEY", "x")
    chat.ask("hi", tool="claude")
    assert chat.calls[0]["keys"] == []


@pytest.mark.parametrize("bad", [{"effort": "extreme"}, {"effort": 'low" -c x="'}, {"tool": "bash"}, {"model": "--dangerous"},
                                 {"model": "x y"}, {"text": "  "}])
def test_unknown_settings_are_refused(chat, bad):
    assert chat.send(**({"text": "hi"} | bad))[0] == 400
    assert not chat.log.exists()


@pytest.mark.parametrize("cid", ["nope", "../../topography", ""])
def test_an_unknown_conversation_is_not_found(chat, cid):
    assert chat.panel.get(f"/api/chat?id={cid}")[0] == 404
    if cid:
        assert chat.send("hi", id=cid)[0] == 404


def test_a_prompt_that_looks_like_an_option_stays_a_prompt(chat):
    chat.ask("--sandbox danger-full-access")
    assert "danger-full-access" not in chat.calls[0]["args"]


# ── stopping and failing ──

def running(chat, text="slow"):
    cid = chat.send(text)[1]["id"]
    for _ in range(200):
        if chat.get(cid)["messages"][-1]["steps"]:
            return cid
        time.sleep(0.05)
    raise AssertionError("never started")


def test_an_answer_can_be_stopped(chat):
    cid = running(chat)
    assert chat.panel.post("/api/chat/stop", {"id": cid})[0] == 200
    chat.wait(cid, "stopped")


def test_two_agents_never_work_in_the_folder_at_once(chat):
    cid = running(chat)
    assert chat.send("hi") == (409, {"error": "busy", "title": "slow"})
    chat.panel.post("/api/chat/stop", {"id": cid})
    chat.wait(cid, "stopped")
    chat.ask("hi")


def test_the_stop_switch_also_stops_conversations(chat):
    cid = running(chat)
    chat.panel.post("/api/stop", {})
    chat.wait(cid, "stopped")
    assert chat.send("hi") == (409, {"error": "stopped"})


def test_closing_the_panel_leaves_no_agent_running(chat):
    cid = running(chat)
    chat.panel.server.server_close()
    assert chat.panel.server.runner.chats[cid]["messages"][-1]["state"] == "stopped"


@pytest.mark.parametrize("tool, text, reason", [("codex", "fail", "usage limit reached"), ("claude", "fail", "limit reached"),
                                                ("claude", "crash", "something broke"), ("antigravity", "fail", "quota reached"),
                                                ("antigravity", "crash", "signed_out")])
def test_a_failure_shows_the_agents_reason(chat, tool, text, reason):
    cid = chat.send(text, tool=tool)[1]["id"]
    assert chat.wait(cid, "failed")["messages"][-1]["error"] == reason


def test_an_answer_cut_off_by_a_crash_of_the_panel_is_not_shown_as_running(chat, panels):  # noqa: F811
    cid = chat.ask("hi")["id"]
    file = ch.channel_dir(chat.env.c) / ".chats" / f"{cid}.json"
    data = json.loads(file.read_text(encoding="utf-8"))
    data["messages"][-1]["state"] = "running"
    file.write_text(json.dumps(data), encoding="utf-8")
    assert panels(chat.env).get(f"/api/chat?id={cid}")[1]["messages"][-1]["state"] == "stopped"


# ── what the page needs to know ──

def test_missing_programs_and_limits_are_reported(chat, monkeypatch):
    monkeypatch.setattr(agents, "program", lambda tool: ["x"] if tool == "claude" else None)
    monkeypatch.setattr(agents, "sandbox_problem", lambda: "missing")
    tools = {t["id"]: t for t in chat.panel.get("/api/chats")[1]["tools"]}
    assert tools["codex"]["installed"] is False
    assert tools["claude"]["installed"] and tools["claude"]["no_commands"] == "missing"
    assert tools["codex"]["no_commands"] == ""
    assert tools["antigravity"]["no_commands"] == "policy"
    assert chat.send("hi") == (409, {"error": "not_installed", "tool": "Codex"})


def test_a_lanes_effort_is_kept_and_becomes_its_agents_default(chat):
    assert chat.panel.post("/api/effort", {"lane": "codex", "effort": "high"})[0] == 200
    assert chat.panel.state["lanes"][0]["effort"] == "high"
    assert chat.panel.state["lanes"][1]["effort"] is None   # a script lane has no such setting
    tools = {t["id"]: t for t in chat.panel.get("/api/chats")[1]["tools"]}
    assert (tools["codex"]["effort"], tools["claude"]["effort"]) == ("high", "medium")
    assert chat.panel.post("/api/effort", {"lane": "mini", "effort": "high"})[0] == 404
    assert chat.panel.post("/api/effort", {"lane": "codex", "effort": "huge"})[0] == 400


def test_an_unchanged_conversation_is_not_sent_again(chat):
    x = chat.ask("hi")
    assert chat.panel.get(f"/api/chat?id={x['id']}&version={x['version']}")[1] == {"unchanged": True}


@pytest.mark.skipif(os.name == "nt", reason="POSIX file modes")
def test_only_the_user_can_read_conversations(chat):
    chat.ask("hi")
    assert (ch.channel_dir(chat.env.c) / ".chats").stat().st_mode & 0o077 == 0


def test_with_a_key_conversations_need_it_too(chat, panels):  # noqa: F811
    panel = panels(chat.env, key=KEY)
    assert panel.get("/api/chats")[0] == 401
    assert panel.post("/api/chat/send", {"tool": "codex", "effort": "low", "text": "hi"})[0] == 401
