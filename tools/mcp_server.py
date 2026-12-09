#!/usr/bin/env python3
"""mcp_server.py — the channel as an MCP server, so agents call tools instead of shell commands.

  topo mcp [--config topography.toml]                       (installed with the [mcp] extra)
  python tools/mcp_server.py [--config topography.toml]     (from a clone, after `pip install mcp`)

Transport: stdio. Register it once per agent tool, for example:
  claude mcp add topography -- topo mcp --config /path/to/topography.toml
  codex mcp add topography -- topo mcp --config /path/to/topography.toml

It changes nothing about the protocol: it reads and writes the same files as channel.py, in the
channel's language, so agents that use the tools and agents that edit files work side by side.
The coordinator uses status / request / wait / review / stop; a lane uses take / heartbeat / submit.
"""

import argparse
import asyncio
import contextlib
import functools
import io
import pathlib
import re
import sys
import time
import types
from typing import Annotated, Literal

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import channel as ch  # noqa: E402

# Words the protocol writes into files, per channel language (statuses, heartbeats, request lines).
WORDS = {
    "en": {"result": "RESULT", "DONE": "DONE", "PARTIAL": "PARTIAL", "STOPPED": "STOPPED",
           "ACCEPT": "ACCEPT", "FIX": "FIX", "working": "working", "idle": "idle", "waiting": "waiting",
           "stopped": "stopped · STOP", "prereq": "Prerequisite", "priority": "Priority", "urgent": "urgent"},
    "tr": {"result": "SONUÇ", "DONE": "BİTTİ", "PARTIAL": "KISMEN", "STOPPED": "DURDU",
           "ACCEPT": "KABUL", "FIX": "DÜZELT", "working": "isleniyor", "idle": "bos", "waiting": "bekliyor",
           "stopped": "durdu · DUR", "prereq": "Ön koşul", "priority": "Öncelik", "urgent": "acil"},
}
NO_PREREQ = {"none", "yok", "-", ""}
REQUEST_SECTIONS = ("goal", "read_first", "steps", "acceptance", "invariants", "limits", "do_not_touch")
MAX_TEXT = 40_000

CONFIG = pathlib.Path("topography.toml")


# ─────────────────────────────── helpers ─────────────────────────────

def cfg() -> dict:
    try:
        return ch.load_config(CONFIG)
    except ch.ConfigError as e:
        raise ValueError(f"Config problem in {CONFIG}: {e}") from e


def W(c: dict) -> dict:
    return WORDS[ch.lang(c)]


def lanes_of(c: dict) -> dict:
    return {a["lane"]: a for a in c["agent"]}


def check_lane(c: dict, lane: str) -> dict:
    known = lanes_of(c)
    if lane not in known:
        raise ValueError(f"Unknown lane '{lane}'. Lanes: {', '.join(known)}")
    return known[lane]


def stop_text(c: dict) -> str | None:
    sw = ch.channel_dir(c) / ch.N(c)["stop"]
    return (ch.read(sw).strip() or "on") if sw.exists() else None


def refuse_if_stopped(c: dict) -> None:
    s = stop_text(c)
    if s:
        raise ValueError(f"The STOP switch is on ({s}): no new requests or results until channel_resume.")


def stamp(p: pathlib.Path) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(p.stat().st_mtime))


def first_line(p: pathlib.Path) -> str:
    return (ch.read(p).splitlines() or [""])[0].lstrip("# ").strip()


def result_status(c: dict, p: pathlib.Path) -> str:
    """DONE / PARTIAL / STOPPED (in the channel's language) from a result's first line."""
    m = re.search(r"·\s*(\S+)", (ch.read(p).splitlines() or [""])[0])
    return m.group(1) if m else ""


def capture(fn, c: dict, **kw) -> dict:
    """Run one of channel.py's cmd_* functions and return its printed output (stdout stays clean for MCP)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = fn(c, types.SimpleNamespace(**kw))
    return {"ok": code == 0, "output": buf.getvalue().strip()}


def folder_dir(c: dict, lane: str | None, folder: str) -> pathlib.Path:
    if folder == "taken":
        n = ch.N(c)
        return ch.channel_dir(c) / n["coordinator"] / n["taken"]
    return ch.lane_dir(c, lane, folder)


def find(c: dict, rid: str) -> list[tuple[str, str, pathlib.Path]]:
    """Every file whose name starts with the id: (lane, folder, path); results first."""
    out = []
    suffix = ch.N(c)["result_suffix"]
    for lane in lanes_of(c):
        for folder in ("results", "working", "inbox", "archive"):
            d = ch.lane_dir(c, lane, folder)
            for p in sorted(d.glob(f"{rid}*")):
                if folder == "results" and not p.name.endswith(suffix):
                    continue
                out.append((lane, folder, p))
    for p in sorted(folder_dir(c, None, "taken").glob(f"{rid}*.md")):
        out.append(("coordinator", "taken", p))
    return out


def heartbeat(c: dict, lane: str, text: str) -> None:
    (ch.lane_dir(c, lane) / ch.N(c)["heartbeat"]).write_text(f"{ch.now()} {text}\n", encoding="utf-8")


def request_field(text: str, label: str) -> str:
    m = re.search(rf"{re.escape(label)}:\s*([^\n]*?)(?:\s{{3}}-|\n|$)", text)
    return m.group(1).strip() if m else ""


def prerequisite_holds(c: dict, text: str) -> tuple[bool, str]:
    value = request_field(text, W(c)["prereq"])
    if value.lower() in NO_PREREQ:
        return True, ""
    rid = value.split()[0]
    done = W(c)["DONE"]
    for lane, folder, p in find(c, rid):
        if folder == "results" and result_status(c, p).upper().startswith(done):
            return True, rid
    return False, rid


def bullets(items: list[str] | None, numbered: bool = False) -> str:
    items = [s.strip() for s in (items or []) if s and s.strip()]
    return "\n".join(f"{i}. {s}" if numbered else f"- {s}" for i, s in enumerate(items, 1))


def results_since(c: dict, lanes: list[str], since: float, ids: list[str] | None) -> list[dict]:
    suffix = ch.N(c)["result_suffix"]
    found = []
    settle = time.time() - 3  # a file younger than this may still be being written
    for lane in lanes:
        for p in ch.lane_dir(c, lane, "results").glob(f"*{suffix}"):
            m = p.stat().st_mtime
            wanted = any(p.name.startswith(i) for i in ids) if ids else m > since
            if wanted and m <= settle:
                found.append((m, lane, p))
    found.sort()
    return [{"lane": lane, "id": p.name[: -len(suffix)], "status": result_status(c, p), "path": str(p),
             "modified": stamp(p), "mtime": m,
             "preview": "\n".join(ch.read(p).splitlines()[:40])} for m, lane, p in found]


def stalled_lane(c: dict, lanes: list[str]) -> dict | None:
    n, limit = ch.N(c), ch.rules(c)["heartbeat_minutes"]
    for lane in lanes:
        hb = ch.lane_dir(c, lane) / n["heartbeat"]
        waiting = ch.count(ch.lane_dir(c, lane, "inbox")) + ch.count(ch.lane_dir(c, lane, "working"))
        if hb.exists() and waiting and (time.time() - hb.stat().st_mtime) / 60 > limit \
                and not ch.QUIET_HEARTBEAT.search(ch.read(hb)):
            return {"lane": lane, "last_heartbeat": stamp(hb), "waiting": waiting,
                    "heartbeat": ch.read(hb).strip()}
    return None


# ─────────────────────────────── server ──────────────────────────────

INSTRUCTIONS = """\
Tools for an agent-topography file channel: a coordinator sends requests to lanes (one agent each),
lanes do the work and write results with a self-check, the coordinator reviews them.
Coordinator: channel_status → channel_request → channel_wait (pass back its cursor) → channel_read →
channel_review (ACCEPT or FIX). Lane agent: channel_take → work → channel_heartbeat now and then →
channel_submit_result. Respect the STOP switch: when channel_status shows it, take and send nothing new.
The channel's README.md holds the full protocol and every lane's INSTRUCTIONS.md its rules."""


def build():
    try:
        from mcp.server.mcpserver import MCPServer as Server  # mcp 2.x
    except ImportError:
        from mcp.server.fastmcp import FastMCP as Server  # mcp 1.x
    try:
        from mcp.server.mcpserver.exceptions import ToolError
    except ImportError:
        from mcp.server.fastmcp.exceptions import ToolError
    from mcp.types import ToolAnnotations
    from pydantic import Field

    def hints(read_only=False, destructive=False, idempotent=False):
        return ToolAnnotations.model_validate({"readOnlyHint": read_only, "destructiveHint": destructive,
                                               "idempotentHint": idempotent, "openWorldHint": False})

    server = Server("agent-topography", instructions=INSTRUCTIONS)

    def tool(annotations):
        """Register a tool; a ValueError from the channel becomes a ToolError the agent can read and act on."""
        def deco(fn):
            if asyncio.iscoroutinefunction(fn):
                @functools.wraps(fn)
                async def wrapper(*a, **kw):
                    try:
                        return await fn(*a, **kw)
                    except ValueError as e:
                        raise ToolError(str(e)) from e
            else:
                @functools.wraps(fn)
                def wrapper(*a, **kw):
                    try:
                        return fn(*a, **kw)
                    except ValueError as e:
                        raise ToolError(str(e)) from e
            return server.tool(annotations=annotations)(wrapper)
        return deco
    LaneName = Annotated[str, Field(description="Lane name from topography.toml, e.g. 'codex'")]
    RequestId = Annotated[str, Field(description="Request ID or its prefix, e.g. '20261209-2124-claude-fix-login'")]

    # ── read ──

    @tool(hints(read_only=True, idempotent=True))
    def channel_status() -> dict:
        """Every lane's queue (inbox / working / results), heartbeat and stall state, plus the STOP switch and lock."""
        c = cfg()
        n, limit = ch.N(c), ch.rules(c)["heartbeat_minutes"]
        if not ch.channel_dir(c).exists():
            raise ValueError(f"No channel at {ch.channel_dir(c)}. Run `topo setup` first.")
        lanes = []
        for a in c["agent"]:
            q = {s: ch.count(ch.lane_dir(c, a["lane"], s)) for s in ("inbox", "working")}
            hb = ch.lane_dir(c, a["lane"]) / n["heartbeat"]
            age = int((time.time() - hb.stat().st_mtime) // 60) if hb.exists() else None
            text = (ch.read(hb).strip().splitlines() or [""])[0] if hb.exists() else ""
            lanes.append({
                "lane": a["lane"], "agent": a["name"], "type": a["type"], "tool": a.get("tool", ""),
                **q, "results": len(list(ch.lane_dir(c, a["lane"], "results").glob(f"*{n['result_suffix']}"))),
                "heartbeat": text, "heartbeat_age_min": age,
                "stalled": bool(age is not None and age > limit and (q["inbox"] + q["working"])
                                and not ch.QUIET_HEARTBEAT.search(text)),
            })
        out = {"channel": str(ch.channel_dir(c)), "language": ch.lang(c), "coordinator": c["coordinator"]["name"],
               "stop": stop_text(c), "lanes": lanes}
        if ch.rules(c)["lock"]["enabled"]:
            lk = ch.channel_dir(c) / n["lock"]
            out["lock"] = ch.read(lk).strip() if lk.exists() else "free"
        return out

    @tool(hints(read_only=True, idempotent=True))
    def channel_list(
        folder: Annotated[Literal["inbox", "working", "results", "archive", "taken"],
                          Field(description="'taken' is the coordinator's reclaimed work and ignores lane")] = "inbox",
        lane: Annotated[str | None, Field(description="One lane; omit for all lanes")] = None,
        limit: Annotated[int, Field(ge=1, le=200)] = 20,
    ) -> dict:
        """List requests or results in one folder: id, title, last change. Results and archive are newest first."""
        c = cfg()
        lanes = ["coordinator"] if folder == "taken" else ([check_lane(c, lane)["lane"]] if lane else list(lanes_of(c)))
        suffix = ch.N(c)["result_suffix"]
        items = []
        for l in lanes:
            d = folder_dir(c, None if folder == "taken" else l, folder)
            for p in d.glob(f"*{suffix}" if folder == "results" else "*.md"):
                rid = p.name[: -len(suffix)] if folder == "results" else p.stem
                items.append({"lane": l, "id": rid, "title": first_line(p), "modified": stamp(p),
                              **({"status": result_status(c, p)} if folder == "results" else {}),
                              "_m": p.stat().st_mtime})
        items.sort(key=lambda x: x["_m"], reverse=folder in ("results", "archive"))
        for x in items:
            x.pop("_m")
        return {"folder": folder, "total": len(items), "items": items[:limit], "truncated": len(items) > limit}

    @tool(hints(read_only=True, idempotent=True))
    def channel_read(
        id: RequestId,
        kind: Annotated[Literal["auto", "request", "result"],
                        Field(description="auto: the result if there is one, else the request")] = "auto",
    ) -> dict:
        """Read a request or a result in full."""
        c = cfg()
        hits = find(c, id)
        if kind == "result":
            hits = [h for h in hits if h[1] == "results"]
        elif kind == "request":
            hits = [h for h in hits if h[1] != "results"]
        if not hits:
            raise ValueError(f"Nothing found for '{id}'" + (f" ({kind})" if kind != "auto" else "")
                             + ". channel_list shows what exists.")
        ids = {h[2].name for h in hits if h[1] == hits[0][1]}
        if len(ids) > 1:
            raise ValueError(f"'{id}' matches several files: {', '.join(sorted(ids))}. Give more of the ID.")
        lane, folder, p = hits[0]
        text = ch.read(p)
        return {"lane": lane, "folder": folder, "path": str(p), "modified": stamp(p),
                "text": text[:MAX_TEXT], "truncated": len(text) > MAX_TEXT}

    @tool(hints(read_only=True, idempotent=True))
    def channel_log(lines: Annotated[int, Field(ge=1, le=500)] = 30) -> dict:
        """The last lines of the channel log (requests, results, ACCEPT / FIX, STOP, reclaims)."""
        c = cfg()
        log = ch.channel_dir(c) / ch.N(c)["log"]
        entries = [l for l in ch.read(log).splitlines() if l.startswith("- ")]
        return {"path": str(log), "lines": entries[-lines:]}

    @tool(hints(read_only=True, idempotent=True))
    def channel_doctor() -> dict:
        """Check the usual setup mistakes: missing repo or channel, API key billing trap, missing guard hook …"""
        return capture(ch.cmd_doctor, cfg())

    # ── coordinator ──

    @tool(hints())
    def channel_request(
        lane: LaneName,
        name: Annotated[str, Field(description="Short name for the ID: lowercase letters, digits, dashes",
                                   pattern=r"^[a-z0-9][a-z0-9-]*$")],
        title: str,
        goal: Annotated[str, Field(description="What should be true when this is done, and why")],
        acceptance: Annotated[list[str], Field(min_length=1, description="Acceptance criteria, measurable where "
                                               "possible; the agent checks each one in its self-check")],
        steps: Annotated[list[str] | None, Field(description="Numbered steps, if the way matters")] = None,
        invariants: Annotated[list[str] | None, Field(description="What must come out exactly the same "
                                                      "(test counts, key numbers, locked data)")] = None,
        read_first: Annotated[str, Field(description="A past commit or file that solved the same kind of problem")] = "",
        limits: Annotated[str, Field(description="Time, scope or cost limits")] = "",
        do_not_touch: Annotated[list[str] | None, Field(description="Files or areas the agent must not change")] = None,
        priority: Literal["normal", "urgent"] = "normal",
        after: Annotated[str | None, Field(description="ID of a request that must be DONE first")] = None,
        sender: Annotated[str | None, Field(description="Sender for the ID; default: the coordinator. "
                                            "A lane sending to a lane gets the coordinator on Cc automatically")] = None,
        force: Annotated[bool, Field(description="Ignore the lane's queue limit")] = False,
    ) -> dict:
        """Open a request in a lane's inbox with a correct ID, filled in, and log it. Refused while STOP is on."""
        c = cfg()
        refuse_if_stopped(c)
        check_lane(c, lane)
        bodies = {"goal": goal, "read_first": read_first, "steps": bullets(steps, numbered=True),
                  "acceptance": bullets(acceptance), "invariants": bullets(invariants), "limits": limits,
                  "do_not_touch": bullets(do_not_touch)}
        sections = {i: bodies[k] for i, k in enumerate(REQUEST_SECTIONS) if bodies[k]}
        p = ch.new_request(c, lane, name, title, sender, priority, f"{after} {W(c)['DONE']}" if after else None,
                           force, sections)
        return {"id": p.stem, "lane": lane, "path": str(p)}

    @tool(hints(read_only=True, idempotent=True))
    async def channel_wait(
        cursor: Annotated[float | None, Field(description="The cursor the previous channel_wait returned; "
                                              "omit on the first call (then only results from now on count)")] = None,
        ids: Annotated[list[str] | None, Field(description="Wait for these request IDs only")] = None,
        lanes: Annotated[list[str] | None, Field(description="Watch these lanes only")] = None,
        timeout_minutes: Annotated[int, Field(ge=1, le=55)] = 10,
    ) -> dict:
        """Wait until a new result arrives or a lane stalls (no heartbeat while work waits).

        Returns event 'result' (with every new result), 'stalled' or 'timeout', and a cursor: pass it back on
        the next call so nothing is missed between calls. Review each result with channel_read + channel_review.
        """
        c = cfg()
        watch = [check_lane(c, l)["lane"] for l in lanes] if lanes else list(lanes_of(c))
        since = cursor if cursor is not None else time.time()
        deadline = time.time() + timeout_minutes * 60
        while True:
            found = results_since(c, watch, since, ids)
            if found:
                return {"event": "result", "results": found, "cursor": max(r["mtime"] for r in found)}
            stalled = stalled_lane(c, watch)
            if stalled:
                return {"event": "stalled", **stalled, "cursor": since,
                        "next": "Log a deadline for the lane; if it passes, channel_reclaim."}
            if time.time() >= deadline:
                return {"event": "timeout", "cursor": since, "next": "Call channel_wait again with this cursor."}
            await asyncio.sleep(5)

    @tool(hints())
    def channel_review(
        id: RequestId,
        verdict: Annotated[Literal["ACCEPT", "FIX"], Field(description="ACCEPT only after checking the evidence "
                                                           "yourself; a correct STOPPED is also ACCEPT")],
        note: Annotated[str, Field(description="One sentence: what you checked, or what is wrong")],
        fix_id: Annotated[str | None, Field(description="With FIX: the ID of the follow-up request")] = None,
    ) -> dict:
        """Write the coordinator's ACCEPT or FIX → <id> line for a result to the log."""
        c = cfg()
        if not [h for h in find(c, id) if h[1] == "results"]:
            raise ValueError(f"No result for '{id}' yet; channel_list folder=results shows what exists.")
        w = W(c)
        status = w["ACCEPT"] if verdict == "ACCEPT" else f"{w['FIX']} → {fix_id or '?'}"
        line = f"{c['coordinator']['name']} · {id} · {status} · {note.strip()}"
        ch.append_log(c, line)
        return {"logged": f"- {ch.now()} · {line}"}

    @tool(hints(idempotent=True))
    def channel_stop(reason: Annotated[str, Field(description="Why; shown to every agent")] = "") -> dict:
        """Kill switch: every agent takes nothing new and says so in its heartbeat. Undo with channel_resume."""
        return capture(ch.cmd_stop, cfg(), reason=reason or None)

    @tool(hints(idempotent=True))
    def channel_resume() -> dict:
        """Turn the STOP switch off; agents continue at their next loop step."""
        return capture(ch.cmd_resume, cfg())

    @tool(hints(destructive=True))
    def channel_reclaim(
        lane: LaneName,
        ids: Annotated[list[str] | None, Field(description="Only these requests; default all waiting")] = None,
        force: Annotated[bool, Field(description="Reclaim although the heartbeat is fresh "
                                     "(only after a logged deadline passed)")] = False,
    ) -> dict:
        """Move a stalled lane's waiting requests to coordinator/taken/ so the coordinator does them itself."""
        c = cfg()
        check_lane(c, lane)
        return capture(ch.cmd_reclaim, c, lane=lane, id=ids or [], force=force)

    @tool(hints())
    def channel_lock(
        action: Literal["status", "acquire", "release"],
        agent: Annotated[str | None, Field(description="Your agent name (acquire / release)")] = None,
        id: Annotated[str | None, Field(description="The request the lock is for (acquire)")] = None,
        force: Annotated[bool, Field(description="Release someone else's stale lock (coordinator only)")] = False,
    ) -> dict:
        """The lock for the shared heavy resource (rules.lock): acquire before using it, release after."""
        c = cfg()
        if not ch.rules(c)["lock"]["enabled"]:
            raise ValueError("No lock is configured (rules.lock.enabled = false).")
        return capture(ch.cmd_lock, c, action=action, agent=agent, id=id, force=force)

    # ── lane ──

    @tool(hints())
    def channel_take(lane: LaneName) -> dict:
        """A lane's next step: resume work in working/, else move the next request whose prerequisite holds
        (urgent first, then oldest) from inbox/ to working/ and return it. Updates the heartbeat."""
        c = cfg()
        check_lane(c, lane)
        w = W(c)
        if stop_text(c):
            heartbeat(c, lane, w["stopped"])
            return {"status": "stopped", "stop": stop_text(c), "next": "Take nothing new; check again later."}
        working = sorted(ch.lane_dir(c, lane, "working").glob("*.md"))
        if working:
            p = working[0]
            heartbeat(c, lane, f"{p.stem} {w['working']}")
            return {"status": "resume", "id": p.stem, "path": str(p), "text": ch.read(p)[:MAX_TEXT]}
        waiting_on = []
        inbox = sorted(ch.lane_dir(c, lane, "inbox").glob("*.md"),
                       key=lambda p: (request_field(ch.read(p), w["priority"]).lower() != w["urgent"], p.name))
        for p in inbox:
            ok, prereq = prerequisite_holds(c, ch.read(p))
            if not ok:
                waiting_on.append(prereq)
                continue
            target = ch.lane_dir(c, lane, "working") / p.name
            p.replace(target)
            heartbeat(c, lane, f"{target.stem} {w['working']}")
            return {"status": "took", "id": target.stem, "path": str(target), "text": ch.read(target)[:MAX_TEXT]}
        if waiting_on:
            heartbeat(c, lane, f"{w['waiting']} {waiting_on[0]}")
            return {"status": "waiting", "prerequisites": waiting_on}
        heartbeat(c, lane, w["idle"])
        return {"status": "idle", "next": f"Nothing to do; check again in {lanes_of(c)[lane].get('poll_minutes', 5)} min."}

    @tool(hints(idempotent=True))
    def channel_heartbeat(
        lane: LaneName,
        text: Annotated[str, Field(description="e.g. '<id> working', 'idle', 'limit 92% · resets 18:40'")],
    ) -> dict:
        """Write the lane's heartbeat (the time is added). Long work: update it now and then."""
        c = cfg()
        check_lane(c, lane)
        heartbeat(c, lane, text.strip())
        return {"heartbeat": f"{ch.now()} {text.strip()}"}

    @tool(hints())
    def channel_submit_result(
        lane: LaneName,
        id: RequestId,
        status: Annotated[Literal["DONE", "PARTIAL", "STOPPED"],
                          Field(description="DONE only if every acceptance criterion passed the self-check")],
        report: Annotated[str, Field(description="The result body in the channel README's format: Done (with "
                                     "evidence), Self-check (each criterion ✔/✘ + evidence), Not done, "
                                     "Not verified, User needed?, Notes")],
        summary: Annotated[str, Field(description="One sentence for the log")],
        keep_in_working: Annotated[bool, Field(description="True for PARTIAL · limit: the request stays in "
                                               "working/ to resume after the quota resets")] = False,
    ) -> dict:
        """Write results/<id>.RESULT.md, move the request to archive/, log it and set the heartbeat to idle."""
        c = cfg()
        refuse_if_stopped(c)
        agent = check_lane(c, lane)["name"]
        n, w = ch.N(c), W(c)
        matches = sorted(ch.lane_dir(c, lane, "working").glob(f"{id}*.md"))
        if len(matches) != 1:
            raise ValueError(f"Expected one request '{id}' in {lane}/working, found {len(matches)}. "
                             "channel_take moves a request there before work starts.")
        req = matches[0]
        rid, word = req.stem, w[status]
        out = ch.lane_dir(c, lane, "results") / f"{rid}{n['result_suffix']}"
        body = report.strip()
        if body.startswith("# "):  # the agent wrote its own header line: keep ours
            body = body.split("\n", 1)[1].lstrip() if "\n" in body else ""
        out.write_text(f"# {w['result']} {rid} · {word}\n{body}\n", encoding="utf-8")
        if not keep_in_working:
            req.replace(ch.lane_dir(c, lane, "archive") / req.name)
        ch.append_log(c, f"{agent} · {rid} · {word} · {summary.strip()}")
        heartbeat(c, lane, w["idle"])
        return {"result": str(out), "archived": not keep_in_working}

    return server


def launch_command(config: pathlib.Path) -> list[str]:
    """The server's command line with absolute paths: works whatever is or isn't on PATH."""
    exe = pathlib.Path(sys.executable).as_posix()
    if ch.PACKAGED:
        return [exe, "-m", "agent_topography", "mcp", "--config", config.as_posix()]
    return [exe, pathlib.Path(__file__).resolve().as_posix(), "--config", config.as_posix()]


def print_config(config: pathlib.Path) -> None:
    import json
    cmd = launch_command(config)
    quoted = " ".join(f'"{a}"' if (" " in a or "\\" in a) else a for a in cmd)
    entry = {"mcpServers": {"topography": {"command": cmd[0], "args": cmd[1:]}}}
    try:
        import mcp  # noqa: F401
        sdk = ""
    except ImportError:
        sdk = ("\n# The MCP SDK is missing in this environment; install it first:\n"
               "#   uv tool install --force \"agent-topography[mcp] @ git+https://github.com/Helyosfer/agent-topography\"")
    print(f"""# Register the channel as MCP tools (absolute paths, so PATH does not matter).{sdk}
# Claude Code:
claude mcp add topography -- {quoted}
# Codex CLI:
codex mcp add topography -- {quoted}
# Gemini CLI (.gemini/settings.json), Cursor (.cursor/mcp.json), any other client: merge this in
{json.dumps(entry, indent=2)}""")


def main() -> int:
    global CONFIG
    sys.stderr.reconfigure(encoding="utf-8")  # the SDK logs tool errors there; keep "·" and "→" readable
    ap = argparse.ArgumentParser(prog="topo mcp", description="Serve the channel as MCP tools over stdio.")
    ap.add_argument("--config", type=pathlib.Path, default=ch.DEFAULT_CONFIG, help="topography.toml")
    ap.add_argument("--print-config", action="store_true",
                    help="print the commands that register this server in Claude Code, Codex and other clients")
    args = ap.parse_args()
    CONFIG = args.config.expanduser().resolve()
    try:
        ch.load_config(CONFIG)
    except ch.ConfigError as e:
        print(f"topo mcp: {e}", file=sys.stderr)
        return 3
    if args.print_config:
        print_config(CONFIG)
        return 0
    try:
        server = build()
    except ImportError:
        print("topo mcp needs the MCP SDK:  pipx install --force \"agent-topography[mcp] @ "
              "git+https://github.com/Helyosfer/agent-topography\"   (or: pip install mcp)", file=sys.stderr)
        return 3
    server.run("stdio")
    return 0


if __name__ == "__main__":
    sys.exit(main())
