#!/usr/bin/env python3
"""Regenerates docs/assets/demo.svg: a terminal recording of a real channel session.

Every command shown is actually run (with --config pointing at the demo config) against a throwaway
channel in a temporary folder; only the agent's own work in the first half (moving the request,
writing the result) is simulated, as the comment in the recording says. The second half makes real
MCP tool calls to tools/mcp_server.py over stdio and shows fields of the real responses.
Temporary paths are shortened to ~/demo.

  python docs/assets/make-demo.py        (needs the MCP SDK: pip install mcp)
"""
from __future__ import annotations

import asyncio
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(__file__).resolve().parent / "demo.svg"
PY = sys.executable

CONFIG = """language = "en"
[project]
name = "My web app"
description = "A small SaaS; solo developer"
repo = "{tmp}/my-web-app"
channel = "{tmp}/my-web-app-channel"
[coordinator]
name = "Claude"
tool = "Claude Code"
model = "Claude Opus 5.5"
quota = "Claude Pro"
[rules]
test_command = "npm test"
red_lines = ["Only the coordinator writes database migrations"]
protected_files = [".env.production"]
[[agent]]
name = "Codex"
lane = "codex"
type = "implementer"
tool = "Codex CLI"
model = "GPT-6.2 Sol"
quota = "ChatGPT Plus"
tasks = ["Components and API endpoints with written acceptance criteria"]
[[agent]]
name = "Researcher"
lane = "research"
type = "research"
tool = "Antigravity"
model = "Gemini"
quota = "Google AI Pro"
tasks = ["Library, license and price research"]
"""

RESULT = """# RESULT {id} · DONE
## Done
- Fixed the redirect loop in src/middleware.ts:41 (session checked before the cookie refresh)
- Added tests/auth/redirect.test.ts: failed before the fix, passes after
## Self-check
- ✔ Expired session lands on /dashboard: npm test → 48 passed, 0 failed
- ✔ Only the two named files changed: git diff --stat → 2 files
## Not verified
- Not tried in a real browser
"""


def run(args: list[str], tmp: str, stdin: str | None = None) -> str:
    p = subprocess.run([PY, *args], cwd=ROOT, input=stdin, capture_output=True, text=True, encoding="utf-8")
    return clean(p.stdout + p.stderr, tmp)


def clean(out: str, tmp: str) -> str:
    out = out.rstrip()
    for t in {tmp, tmp.replace("\\", "/"), str(pathlib.Path(tmp).resolve()),
              pathlib.Path(tmp).resolve().as_posix()}:
        out = out.replace(t, "~/demo")
    return out.replace("~/demo\\", "~/demo/").replace("\\", "/") if "~/demo" in out else out


def session() -> list[tuple[str, str]]:
    """[(kind, text)]: kind is 'cmd', 'note' or 'out'."""
    lines: list[tuple[str, str]] = []
    tmp = tempfile.mkdtemp(prefix="topo-demo-")
    try:
        cfg = pathlib.Path(tmp) / "topography.toml"
        cfg.write_text(CONFIG.format(tmp=pathlib.Path(tmp).as_posix()), encoding="utf-8")
        (pathlib.Path(tmp) / "my-web-app").mkdir()
        c = ["--config", str(cfg)]

        def show(cmd: str, args: list[str], keep=None, stdin=None):
            lines.append(("cmd", cmd))
            out = run(args, tmp, stdin)
            out_lines = out.splitlines()
            if keep:
                out_lines = keep(out_lines)
            lines.extend(("out", l) for l in out_lines)

        show("python tools/channel.py setup", ["tools/channel.py", "setup", *c],
             keep=lambda ls: [l for l in ls if l.strip().startswith(("Channel:", "created"))
                              and ("START" in l or "INSTRUCTIONS" in l or "Channel" in l or "README" in l)])
        lines.append(("note", "# paste START.md into each agent once; from here the loop runs by itself"))
        show('python tools/channel.py request --lane codex --name fix-login --title "Fix the login redirect loop"',
             ["tools/channel.py", "request", *c, "--lane", "codex", "--name", "fix-login",
              "--title", "Fix the login redirect loop"])

        # Simulated agent work: Codex takes the request and reports back
        ch = pathlib.Path(tmp) / "my-web-app-channel"
        req = next((ch / "codex" / "inbox").glob("*.md"))
        rid = req.stem
        req = req.replace(ch / "codex" / "working" / req.name)
        (ch / "codex" / "heartbeat.txt").write_text(f"{time.strftime('%Y-%m-%d %H:%M')} {rid} working\n", encoding="utf-8")
        show("python tools/channel.py status", ["tools/channel.py", "status", *c],
             keep=lambda ls: [l for l in ls if l.strip() and not l.startswith("Channel")])
        # The watcher starts first and really waits: it only reports a result that appears after it started
        watch = subprocess.Popen([PY, "tools/channel.py", "watch", *c, "--interval", "1"], cwd=ROOT,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        time.sleep(3)
        lines.append(("cmd", "python tools/channel.py watch      # waits in the background"))
        lines.append(("note", "# … Codex does the work, checks every acceptance criterion, writes its result …"))
        req.replace(ch / "codex" / "archive" / req.name)
        (ch / "codex" / "results" / f"{rid}.RESULT.md").write_text(RESULT.format(id=rid), encoding="utf-8")
        (ch / "codex" / "heartbeat.txt").write_text(f"{time.strftime('%Y-%m-%d %H:%M')} idle\n", encoding="utf-8")
        out, _ = watch.communicate(timeout=60)
        lines.extend(("out", l) for l in clean(out, tmp).splitlines()[:11])
        lines.append(("note", "# the coordinator checks the evidence itself, then writes ACCEPT or FIX to LOG.md"))
        hook = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git add -A && git commit -m wip"}})
        show("git add -A && git commit -m wip      # an agent forgets the rule …",
             ["tools/guard.py", "claude-hook", *c], stdin=hook,
             keep=lambda ls: [re.sub(r"^guard \(topography\.toml\): ", "✋ guard: ", l) for l in ls])
        lines.extend(asyncio.run(mcp_part(cfg, tmp)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return lines


async def mcp_part(cfg: pathlib.Path, tmp: str) -> list[tuple[str, str]]:
    """The same loop through `topo mcp`: real tool calls over stdio, real responses (selected fields)."""
    from mcp import Client, StdioServerParameters

    lines: list[tuple[str, str]] = [
        ("sep", ""),
        ("note", "# the same loop as MCP tools, for any agent with an MCP client:"),
        ("cmd", "claude mcp add topography -- topo mcp --config topography.toml"),
    ]
    params = StdioServerParameters(command=PY, args=[str(ROOT / "tools" / "mcp_server.py"), "--config", str(cfg)],
                                   cwd=str(ROOT))

    def data(r) -> dict:
        if getattr(r, "is_error", None) or getattr(r, "isError", None):
            raise RuntimeError(r.content[0].text)
        sc = getattr(r, "structured_content", None) or getattr(r, "structuredContent", None)
        return sc if sc is not None else json.loads(r.content[0].text)

    def call_line(who: str, text: str) -> None:
        lines.append(("mcp", f"{who:<7}▸ {text}"))

    def ret(d: dict) -> None:
        lines.append(("ret", "         → " + clean(json.dumps(d, ensure_ascii=False), tmp)))

    async with Client(params) as cl:
        call = lambda tool, **a: cl.call_tool(tool, a)
        call_line("Claude", 'channel_request(lane="codex", name="add-health", title="Add a /health endpoint",')
        lines.append(("mcp", '                         goal="…", acceptance=["GET /health → 200 {status: ok}", "npm test passes"])'))
        r = data(await call("channel_request", lane="codex", name="add-health", title="Add a /health endpoint",
                            goal="A health check for the load balancer",
                            acceptance=["GET /health → 200 {status: ok}", "npm test passes"]))
        rid = r["id"]
        ret({"id": rid, "lane": r["lane"]})
        call_line("Codex", 'channel_take(lane="codex")')
        t = data(await call("channel_take", lane="codex"))
        ret({"status": t["status"], "id": t["id"]})
        cursor = time.time()
        call_line("Codex", f'channel_submit_result(lane="codex", id="{rid}", status="DONE", report="…")')
        s = data(await call("channel_submit_result", lane="codex", id=rid, status="DONE",
                            report="## Done\n- GET /health added\n## Self-check\n- ✔ curl /health → 200\n- ✔ npm test → 49 passed",
                            summary="/health added, 49 tests pass"))
        res = pathlib.Path(s["result"])
        ret({"result": f"{res.parent.parent.name}/{res.parent.name}/{res.name}", "archived": s["archived"]})
        call_line("Claude", "channel_wait(cursor=…)                   # returns when a result lands")
        w = data(await call("channel_wait", cursor=cursor, timeout_minutes=1))
        ret({"event": w["event"], "results": [{"id": x["id"], "status": x["status"]} for x in w.get("results", [])]})
        call_line("Claude", f'channel_review(id="{rid}", verdict="ACCEPT", note="ran curl /health myself")')
        v = data(await call("channel_review", id=rid, verdict="ACCEPT", note="ran curl /health myself"))
        ret({"logged": v["logged"]})
    return lines


def svg(lines: list[tuple[str, str]]) -> str:
    font, lh, pad, top = 13, 19, 18, 44
    width = 1000
    colors = {"cmd": "#e6edf3", "note": "#7d8590", "out": "#a5b1bd", "mcp": "#d2a8ff", "ret": "#a5b1bd"}
    rows = []
    y = top + pad
    for kind, text in lines:
        if kind == "sep":
            y += 4
            rows.append(f'<line x1="{pad}" x2="{width - pad}" y1="{y - lh + 6}" y2="{y - lh + 6}" stroke="#30363d"/>')
            continue
        if kind == "cmd":
            y += 6
            rows.append(f'<text x="{pad}" y="{y}"><tspan fill="#3fb950">$ </tspan>'
                        f'<tspan fill="{colors["cmd"]}">{html.escape(text)}</tspan></text>')
        else:
            fill = colors[kind]
            if kind == "out" and ("✋" in text or text.startswith(("RESULT", "BUSY"))):
                fill = "#f0883e" if "✋" in text else "#58a6ff"
            if kind == "ret" and ("DONE" in text or "ACCEPT" in text):
                fill = "#3fb950"
            if kind == "out" and "✔" in text:
                fill = "#3fb950"
            rows.append(f'<text x="{pad}" y="{y}" fill="{fill}">{html.escape(text)}</text>')
        y += lh
    height = y + pad
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="A terminal session: setting up a channel, opening a request, the watcher picking up the agent's result, guard.py refusing git add -A, then the same loop as MCP tool calls">
<style>text {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace; font-size: {font}px; white-space: pre; }}</style>
<rect width="{width}" height="{height}" rx="10" fill="#0d1117"/>
<rect width="{width}" height="32" rx="10" fill="#161b22"/>
<rect y="22" width="{width}" height="10" fill="#161b22"/>
<circle cx="20" cy="16" r="6" fill="#ff5f57"/><circle cx="40" cy="16" r="6" fill="#febc2e"/><circle cx="60" cy="16" r="6" fill="#28c840"/>
<text x="{width // 2}" y="21" fill="#7d8590" text-anchor="middle" style="font-size:12px">agent-topography · demo</text>
{chr(10).join(rows)}
</svg>
"""


if __name__ == "__main__":
    try:
        import mcp  # noqa: F401
    except ImportError:
        sys.exit("make-demo.py needs the MCP SDK for the MCP half: pip install mcp")
    OUT.write_text(svg(session()), encoding="utf-8")
    print(f"wrote {OUT}")
