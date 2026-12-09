#!/usr/bin/env python3
"""guard.py — turns the channel's hard rules into checks a machine enforces.

The instruction files tell agents the rules; this script stops the common slips even when an
agent forgets them. Python 3.11+ standard library only.

  python tools/guard.py pre-commit  [--config topography.toml]
      Git pre-commit hook (works for EVERY agent that commits, whatever its tool):
      refuses a commit that touches a protected file.

  python tools/guard.py install     [--config …] [--repo <path>]
      Writes .git/hooks/pre-commit in the repo (and the coordinator's worktree) to call the above.
      Never overwrites an existing hook: it prints what to add instead.

  python tools/guard.py claude-hook [--config …]
      Claude Code PreToolUse hook (reads the tool call as JSON on stdin; exit 2 blocks it):
        - git add -A / --all / .        (commit with explicit paths only)
        - git push --force / -f          (never rewrite shared history)
        - git commit --no-verify          (would skip this guard)
        - setting ANTHROPIC_API_KEY       (can switch Claude Code to API billing)
        - writing a protected file
        - writing into the channel while the STOP switch is on
      Hook snippet for .claude/settings.json:  python tools/guard.py claude-hook --print-settings
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import channel  # noqa: E402

BASH_RULES = [
    (re.compile(r"\bgit\s+add\s+(-A\b|--all\b|\.(\s|$)|\*)"),
     "`git add -A` / `git add .` is not allowed: stage explicit paths only."),
    (re.compile(r"\bgit\s+push\b[^|;&]*\s(--force\b|-f\b|--force-with-lease\b)"),
     "Force-push is not allowed: never rewrite shared history. Ask the user."),
    (re.compile(r"\bgit\s+commit\b[^|;&]*\s(--no-verify\b|-n\b)"),
     "`--no-verify` would skip the guard hook. Fix what the hook reports instead."),
    (re.compile(r"\bANTHROPIC_API_KEY\s*="),
     "Do not set ANTHROPIC_API_KEY: Claude Code may switch from the subscription to API billing. "
     "Script workers read CHANNEL_WORKER_KEY."),
    (re.compile(r"\b(setx|SetEnvironmentVariable)\b[^|;&]*ANTHROPIC_API_KEY"),
     "Do not set ANTHROPIC_API_KEY: Claude Code may switch from the subscription to API billing."),
]


def protected(c: dict) -> list[pathlib.Path]:
    out = []
    roots = [channel.expand(c["project"]["repo"])]
    if c["coordinator"].get("worktree"):
        roots.append(channel.expand(c["coordinator"]["worktree"]))
    for f in channel.rules(c)["protected_files"]:
        p = pathlib.Path(os.path.expanduser(f))
        out += [p.resolve()] if p.is_absolute() else [(r / f).resolve() for r in roots]
    return out


def is_protected(c: dict, path: str, cwd: pathlib.Path | None = None) -> bool:
    p = pathlib.Path(path)
    if not p.is_absolute():
        p = (cwd or pathlib.Path.cwd()) / p
    p = p.resolve()
    return any(p == q for q in protected(c))


def stop_on(c: dict) -> bool:
    return (channel.channel_dir(c) / channel.N(c)["stop"]).exists()


# ─────────────────────────────── modes ───────────────────────────────

def pre_commit(c: dict) -> int:
    out = subprocess.run(["git", "diff", "--cached", "--name-only", "-z"], capture_output=True, text=True)
    if out.returncode:
        print(out.stderr, file=sys.stderr)
        return 1
    top = pathlib.Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                                      text=True).stdout.strip())
    bad = [f for f in out.stdout.split("\0") if f and is_protected(c, f, top)]
    if bad:
        print("guard: commit refused, it touches protected files:\n  " + "\n  ".join(bad) +
              "\nUnstage them (git restore --staged <file>) and restore their content.", file=sys.stderr)
        return 1
    return 0


def claude_hook(c: dict) -> int:
    try:
        call = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    tool, inp = call.get("tool_name", ""), call.get("tool_input", {}) or {}
    cwd = pathlib.Path(call.get("cwd") or os.getcwd())
    reasons = []
    if tool in ("Bash", "PowerShell"):
        cmd = inp.get("command", "")
        reasons += [msg for rx, msg in BASH_RULES if rx.search(cmd)]
        for word in re.findall(r"(?:>|>>|Out-File|Set-Content|-o)\s+[\"']?([^\s\"'|;&]+)", cmd):
            if is_protected(c, word, cwd):
                reasons.append(f"`{word}` is a protected file.")
    elif tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        path = inp.get("file_path") or inp.get("notebook_path") or ""
        if path and is_protected(c, path, cwd):
            reasons.append(f"`{path}` is a protected file (rules.protected_files): no agent may change it.")
        if path and stop_on(c):
            try:
                inside = pathlib.Path(path).resolve().is_relative_to(channel.channel_dir(c))
            except OSError:
                inside = False
            if inside:
                reasons.append("The channel STOP switch is on: no new requests or results until `channel.py resume`.")
    if reasons:
        print("guard (topography.toml): " + " ".join(reasons), file=sys.stderr)
        return 2
    return 0


def install(c: dict, extra: list[str]) -> int:
    me = pathlib.Path(__file__).resolve().as_posix()
    cfg = pathlib.Path(c["_file"]).as_posix()
    exe = pathlib.Path(sys.executable).as_posix()
    line = f'"{exe}" "{me}" pre-commit --config "{cfg}" || exit 1'
    repos = [channel.expand(c["project"]["repo"])] + [channel.expand(r) for r in extra]
    if c["coordinator"].get("worktree"):
        repos.append(channel.expand(c["coordinator"]["worktree"]))
    rc = 0
    for repo in repos:
        if not repo.exists():
            print(f"skip (missing): {repo}")
            continue
        git_dir = subprocess.run(["git", "-C", str(repo), "rev-parse", "--git-common-dir"], capture_output=True,
                                 text=True)
        if git_dir.returncode:
            print(f"skip (not a git repo): {repo}")
            continue
        hooks = (repo / git_dir.stdout.strip()).resolve() / "hooks"
        hook = hooks / "pre-commit"
        if hook.exists():
            if me in hook.read_text(encoding="utf-8", errors="replace"):
                print(f"already installed: {hook}")
            else:
                print(f"exists, not changed: {hook}\n  add this line to it:\n  {line}")
                rc = 1
            continue
        hooks.mkdir(parents=True, exist_ok=True)
        hook.write_text("#!/bin/sh\n# topography guard: refuses commits that touch protected files\n" + line + "\n",
                        encoding="utf-8", newline="\n")
        hook.chmod(0o755)
        print(f"installed: {hook}")
    return rc


def print_settings(c: dict) -> int:
    me = pathlib.Path(__file__).resolve().as_posix()
    exe = pathlib.Path(sys.executable).as_posix()
    cmd = f'"{exe}" "{me}" claude-hook --config "{pathlib.Path(c["_file"]).as_posix()}"'
    print(json.dumps({"hooks": {"PreToolUse": [{
        "matcher": "Bash|PowerShell|Edit|Write|MultiEdit|NotebookEdit",
        "hooks": [{"type": "command", "command": cmd}]}]}}, indent=2))
    print("\nMerge this into the coordinator's .claude/settings.json (project) or ~/.claude/settings.json (user).",
          file=sys.stderr)
    return 0


def checksums(c: dict) -> int:
    """SHA256 of every protected file: agents paste this at the start and end of a task."""
    for p in protected(c):
        h = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "(missing)"
        print(f"{h}  {p.as_posix()}")
    return 0


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="guard.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("mode", choices=["pre-commit", "install", "claude-hook", "checksums"])
    ap.add_argument("--config", type=pathlib.Path, default=channel.DEFAULT_CONFIG)
    ap.add_argument("--repo", nargs="*", default=[], help="install: extra repositories or worktrees")
    ap.add_argument("--print-settings", action="store_true", help="claude-hook: print the settings.json snippet")
    a = ap.parse_args()
    try:
        c = channel.load_config(a.config)
    except channel.ConfigError as e:
        print(e, file=sys.stderr)
        # A broken config must not lock every agent out of every tool: hooks fail open, loudly.
        return 0 if a.mode == "claude-hook" else 3
    if a.mode == "claude-hook":
        return print_settings(c) if a.print_settings else claude_hook(c)
    return {"pre-commit": pre_commit, "checksums": checksums}.get(a.mode, lambda c: install(c, a.repo))(c)


if __name__ == "__main__":
    sys.exit(main())
