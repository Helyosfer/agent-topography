#!/usr/bin/env python3
"""guard.py — turns the channel's hard rules into checks a machine enforces.

The instruction files tell agents the rules; this script stops the common slips even when an
agent forgets them. Python 3.11+ standard library only.

  python tools/guard.py pre-commit  [--config topography.toml]
      Git pre-commit hook (works for EVERY agent that commits, whatever its tool):
      refuses a commit that changes, moves or deletes a protected file.

  python tools/guard.py install     [--config …] [--repo <path>]
      Writes .git/hooks/pre-commit in the repo (and the coordinator's worktree) to call the above.
      Never overwrites an existing hook or writes into a custom core.hooksPath: it prints what to add.

  python tools/guard.py claude-hook [--config …]
      Claude Code PreToolUse hook (reads the tool call as JSON on stdin; exit 2 blocks it):
        - git add -A / -u / . and git commit -a   (commit with explicit paths only)
        - git push --force / -f / +branch          (never rewrite shared history)
        - git commit --no-verify                   (would skip this guard)
        - setting ANTHROPIC_API_KEY                (can switch Claude Code to API billing)
        - writing, moving or deleting a protected file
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

ADD_ALL = "`git add -A` / `git add .` / `git add -u` is not allowed: stage explicit paths only."
COMMIT_ALL = "`git commit -a` commits every changed file, other agents' too: name the paths (`git commit --only <paths>`)."
FORCE_PUSH = "Force-push is not allowed: never rewrite shared history. Ask the user."
NO_VERIFY = "`--no-verify` would skip the guard hook. Fix what the hook reports instead."
API_KEY = ("Do not set ANTHROPIC_API_KEY: Claude Code may switch from the subscription to API billing. "
           "Script workers read CHANNEL_WORKER_KEY.")

SETS_API_KEY = re.compile(r"\bANTHROPIC_API_KEY\s*=|\b(setx|SetEnvironmentVariable)\b[^|;&]*ANTHROPIC_API_KEY")
# For a command that can't be split into words (an unclosed quote): looser, and may refuse too much.
UNPARSED_RULES = [
    (re.compile(r"\bgit\s+add\s+(-A\b|--all\b|\.(\s|$)|\*)"), ADD_ALL),
    (re.compile(r"\bgit\s+push\b[^|;&]*\s(--force\b|-f\b|--force-with-lease\b)"), FORCE_PUSH),
    (re.compile(r"\bgit\s+commit\b[^|;&]*\s(--no-verify\b|-n\b)"), NO_VERIFY),
]
REDIRECT = re.compile(r"(?:>>?\s*|(?:Out-File|Set-Content|-o)\s+)[\"']?([^\s\"'|;&<>]+)")

SHELLS = {"bash", "sh", "zsh", "dash", "pwsh", "powershell"}
WRAPPERS = {"sudo", "env", "command", "time", "nohup", "exec"}
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
WHOLE_TREE = {".", "./", "..", "../", "*", ":/", ":"}


def commands(line: str) -> list[list[str]] | None:
    """A shell line as simple commands, each a list of words with quotes resolved; None if it can't be split."""
    lexer = shlex.shlex(line, posix=True, punctuation_chars=";|&()\n")
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    try:
        words = list(lexer)
    except ValueError:
        return None
    out: list[list[str]] = [[]]
    for w in words:
        if w and not w.strip(";|&()\n"):
            out.append([])
        else:
            out[-1].append(w)
    found = []
    for words in out:
        while words and (words[0] in WRAPPERS or re.match(r"\w+=", words[0])):
            words = words[1:]
        if not words:
            continue
        name = program(words[0])
        script = next((words[i + 1] for i, w in enumerate(words[:-1])
                       if re.fullmatch(r"-[a-z]*c|-Command", w)), None) if name in SHELLS else None
        found += (commands(script) or []) if script else [words]
    return found


def program(word: str) -> str:
    return re.split(r"[/\\]", word)[-1].removesuffix(".exe")


def options(words: list[str], with_value: str, attached_value: str = "") -> tuple[set[str], list[str]]:
    """({'-a', '--force', …}, positional words). Splits '-anm' and skips option values: `with_value` letters
    may take the next word (-m msg), `attached_value` letters only the rest of their own (-Skey)."""
    flags, rest, i = set(), [], 0
    while i < len(words):
        w = words[i]
        i += 1
        if w == "--":
            return flags, rest + words[i:]
        if w.startswith("--"):
            flags.add(w.split("=", 1)[0])
        elif w.startswith("-") and len(w) > 1:
            for j, letter in enumerate(w[1:], 1):
                flags.add(f"-{letter}")
                if letter in with_value:
                    i += j == len(w) - 1   # the value is the next word, unless attached to this one
                    break
                if letter in attached_value:
                    break
        else:
            rest.append(w)
    return flags, rest


def git_problems(words: list[str]) -> list[str]:
    """What is wrong with one `git …` command (words after `git`)."""
    skips_hooks = False
    while words and words[0].startswith("-"):
        if words[0] in GIT_OPTIONS_WITH_VALUE:
            skips_hooks |= words[0] == "-c" and " ".join(words[1:2]).lower().startswith("core.hookspath")
            words = words[1:]
        words = words[1:]
    if not words:
        return []
    sub, args = words[0], words[1:]
    if sub == "add":
        flags, paths = options(args, "")
        if flags & {"-A", "--all"} or set(paths) & WHOLE_TREE or (flags & {"-u", "--update"} and not paths):
            return [ADD_ALL]
    elif sub == "push":
        flags, refs = options(args, "o")
        if flags & {"-f", "--force", "--force-with-lease", "--mirror"} or any(x.startswith("+") for x in refs):
            return [FORCE_PUSH]
    elif sub == "commit":
        flags, _ = options(args, "mFCct", "Su")
        return [NO_VERIFY] * (skips_hooks or bool(flags & {"-n", "--no-verify"})) + [COMMIT_ALL] * bool(flags & {"-a", "--all"})
    return []


def written_paths(words: list[str]) -> tuple[list[str], list[str]]:
    """(files a simple command writes, files or folders it moves or deletes). The usual ways, not every one."""
    name, args = program(words[0]), words[1:]
    if name == "git" and args[:1] in (["mv"], ["rm"]):
        name, args = args[0], args[1:]
    paths = [a for a in args if not a.startswith("-")]
    if name in ("rm", "shred", "unlink"):
        return [], paths
    if name in ("cp", "mv", "install", "ln") and len(paths) > 1:
        *sources, target = paths
        into_folder = [f"{target}/{program(x)}" for x in sources]   # if the target is a folder
        return [target, *into_folder], sources if name == "mv" else []
    if name in ("tee", "truncate") or (name in ("sed", "perl")
                                       and any(re.match(r"-[a-zA-Z]*i|--in-place", a) for a in args)):
        return paths, []
    return [], []


def bash_problems(c: dict, line: str, cwd: pathlib.Path) -> list[str]:
    parsed = commands(line)
    problems = [API_KEY] if SETS_API_KEY.search(line) else []
    written, removed = REDIRECT.findall(line), []
    if parsed is None:
        problems += [msg for rx, msg in UNPARSED_RULES if rx.search(line)]
    for words in parsed or []:
        if program(words[0]) == "git":
            problems += git_problems(words[1:])
        w, r = written_paths(words)
        written += w
        removed += r
    problems += [f"`{x}` is protected (rules.protected_files)." for x in written + removed if is_protected(c, x, cwd)]
    problems += [f"`{x}` contains protected files." for x in removed if holds_protected(c, x, cwd)]
    return list(dict.fromkeys(problems))


def protected(c: dict) -> list[pathlib.Path]:
    out = []
    roots = [channel.expand(c["project"]["repo"])]
    if c["coordinator"].get("worktree"):
        roots.append(channel.expand(c["coordinator"]["worktree"]))
    for f in channel.rules(c)["protected_files"]:
        p = pathlib.Path(os.path.expanduser(f))
        out += [p.resolve()] if p.is_absolute() else [(r / f).resolve() for r in roots]
    return out


def full_path(path: str, cwd: pathlib.Path | None) -> pathlib.Path | None:
    """None for a word that can't be a path (too long, an unknown ~user)."""
    try:
        return ((cwd or pathlib.Path.cwd()) / pathlib.Path(path).expanduser()).resolve()
    except (OSError, RuntimeError, ValueError):
        return None


def is_protected(c: dict, path: str, cwd: pathlib.Path | None = None) -> bool:
    """A protected file, or anything under a protected folder."""
    p = full_path(path, cwd)
    return p is not None and any(p.is_relative_to(q) for q in protected(c))


def holds_protected(c: dict, path: str, cwd: pathlib.Path | None = None) -> bool:
    """A folder with something protected in it: `rm -rf` on it would take that along."""
    p = full_path(path, cwd)
    return p is not None and any(q.is_relative_to(p) for q in protected(c))


def stop_on(c: dict) -> bool:
    return (channel.channel_dir(c) / channel.N(c)["stop"]).exists()


# ─────────────────────────────── modes ───────────────────────────────

def pre_commit(c: dict) -> int:
    # --no-renames: otherwise a moved file is listed under its new name only, and moving a protected file passes.
    out = subprocess.run(["git", "diff", "--cached", "--name-only", "--no-renames", "-z"], capture_output=True,
                         text=True, encoding="utf-8")
    if out.returncode:
        print(out.stderr, file=sys.stderr)
        return 1
    top = pathlib.Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                                      text=True, encoding="utf-8").stdout.strip())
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
        reasons += bash_problems(c, inp.get("command", ""), cwd)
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
        hooks, custom = channel.hooks_dir(repo)
        if hooks is None:
            print(f"skip (not a git repo): {repo}")
            continue
        hook = hooks / "pre-commit"
        if hook.exists():
            if me in hook.read_text(encoding="utf-8", errors="replace"):
                print(f"already installed: {hook}")
            else:
                print(f"exists, not changed: {hook}\n  add this line to it:\n  {line}")
                rc = 1
            continue
        if custom:   # often a folder in the repo or shared by all repos: this machine's paths don't belong there
            print(f"core.hooksPath is set, nothing written: {hook}\n  create it (executable) with this line:\n  {line}")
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
    files = [f for p in protected(c) for f in (sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p])]
    for p in files:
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
