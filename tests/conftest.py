"""Every test runs the real tools against a throwaway git repo and channel."""
import argparse
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import time

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))
import channel as ch  # noqa: E402

CONFIG = """\
language = "{language}"
[project]
name = "Test"
repo = "{base}/repo"
channel = "{base}/chan"
[coordinator]
name = "{coordinator}"
[rules]
protected_files = ["locked.txt", "data"]
[rules.lock]
enabled = true
process_pattern = "{pattern}"
[[agent]]
name = "Codex"
lane = "codex"
type = "implementer"
tool = "Codex CLI"
[[agent]]
name = "Mini"
lane = "mini"
type = "script"
model = "{model}"
"""


def git(cwd, *args, check=True):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args],
                          cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=check, env=env)


class Env:
    def __init__(self, base, **over):
        self.base = base
        self.repo = base / "repo"
        self.config = base / "topography.toml"
        values = {"language": "en", "coordinator": "Claude", "pattern": "no-such-process", "model": "claude-haiku-5-5",
                  "base": base.as_posix()} | over
        self.config.write_text(CONFIG.format(**values), encoding="utf-8")

    @property
    def c(self):
        return ch.load_config(self.config)

    def run(self, tool, *args, stdin=None, cwd=None):
        return subprocess.run([sys.executable, str(TOOLS / tool), *args[:1], "--config", str(self.config), *args[1:]],
                              cwd=cwd or self.repo, input=stdin, capture_output=True, text=True, encoding="utf-8", timeout=20)

    def topo(self, *args):
        return self.run("channel.py", *args)

    def dir(self, lane, folder):
        return ch.lane_dir(self.c, lane, folder)

    def request(self, lane="codex", name="job", **kw):
        return ch.new_request(self.c, lane, name, "Title", force=True, **kw)

    def result(self, lane, rid, word="DONE"):
        p = self.dir(lane, "results") / f"{rid}{ch.N(self.c)['result_suffix']}"
        p.write_text(f"# RESULT {rid} · {word}\n", encoding="utf-8")
        return p

    def heartbeat(self, lane, text, minutes_ago=0):
        p = ch.lane_dir(self.c, lane, "heartbeat")
        p.write_text(f"2026-01-01 00:00 {text}\n", encoding="utf-8")
        t = time.time() - minutes_ago * 60
        os.utime(p, (t, t))

    def hook(self, tool_name, **tool_input):
        call = {"tool_name": tool_name, "tool_input": tool_input, "cwd": str(self.repo)}
        return self.run("guard.py", "claude-hook", stdin=json.dumps(call))


@pytest.fixture
def make(tmp_path):
    def build(setup=True, **over):
        env = Env(tmp_path, **over)
        env.repo.mkdir()
        git(env.repo, "init", "-q")
        (env.repo / "data").mkdir()
        for f in ("locked.txt", "data/x.csv", "free.txt"):
            (env.repo / f).write_text("original\n", encoding="utf-8")
        git(env.repo, "add", "locked.txt", "data/x.csv", "free.txt")
        git(env.repo, "commit", "-qm", "init")
        if setup:
            assert ch.cmd_setup(env.c, argparse.Namespace(dry_run=False, refresh=False)) == 0
        return env
    return build


@pytest.fixture
def env(make):
    return make()


@pytest.fixture(scope="session")
def worker():
    spec = importlib.util.spec_from_file_location("api_worker", TOOLS / "api-worker.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
