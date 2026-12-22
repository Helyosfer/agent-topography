#!/usr/bin/env python3
"""ui_server.py — the channel as a control panel in your browser.

  topo ui [--config topography.toml] [--port 8765] [--no-browser]       (installed)
  python tools/ui_server.py [--config …]                                (from a clone)
  topo ui --host 100.101.102.103        also from your phone, over a VPN such as Tailscale or WireGuard

The simple panel (/) is a conversation with Codex, Claude or Antigravity, with the thinking effort chosen per message;
agents.py runs them, confined to the project folder.
The advanced panel (/advanced) shows what waits for you (stalled lanes, results nobody reviewed), every lane's
work and the log. Its buttons do what channel.py does, on the same files, under the name "User" in the log:
accept a result or ask for a fix, open a request, stop and resume, take back a stalled lane's work.

It listens on this computer only, and answers only its own page: other websites open in the same browser
can neither read the channel nor press its buttons. With --host it listens on that one address instead and
asks for a key, kept in ~/.config/agent-topography/ui-key; public addresses are refused, because the panel
gives agents work and speaks plain HTTP: the VPN does the encrypting. Python 3.11+ standard library only.
"""
from __future__ import annotations

import argparse
import hmac
import ipaddress
import json
import os
import pathlib
import re
import secrets
import signal
import socket
import sys
import threading
import types
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agents  # noqa: E402
import channel as ch  # noqa: E402
from agents import Refused  # noqa: E402

PAGES = pathlib.Path(__file__).resolve().parent / "ui"
FILES = {"/": ("index.html", "text/html"), "/advanced": ("index.html", "text/html"), "/ui/style.css": ("style.css", "text/css"),
         **{f"/ui/{x}.js": (f"{x}.js", "text/javascript") for x in ("common", "advanced", "chat")}}
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src data:; "
          "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
USER = {"en": "User", "tr": "Kullanıcı"}
FIX_TITLE = {"en": "Fix: {title}", "tr": "Düzelt: {title}"}
FIX_ACCEPTANCE = {"en": "- What the review found is fixed, with evidence\n- Every acceptance criterion of {id} still holds",
                  "tr": "- Denetimde bulunan sorun giderildi, kanıtı yazıldı\n- {id} isteğinin bütün kabul ölçütleri hâlâ tutuyor"}
LOG_LINES = 40
MAX_BODY = 200_000
LOG_LINE = re.compile(r"- (\d{4}-\d\d-\d\d \d\d:\d\d) · (.*)")
LOCAL_NAMES = {"127.0.0.1", "localhost"}
KEY_FILE = pathlib.Path("~/.config/agent-topography/ui-key")


# ─────────────────────────────── reading ─────────────────────────────

def load(config: pathlib.Path) -> dict:
    try:
        c = ch.load_config(config)
    except ch.ConfigError as e:
        raise Refused(409, "bad_config", detail=str(e)) from e
    if not ch.channel_dir(c).is_dir():
        raise Refused(409, "no_channel")
    return c


def title_of(text: str, rid: str) -> str:
    """'# REQUEST <id> · Title' → 'Title'."""
    return (text.splitlines() or [""])[0].partition("·")[2].strip() or rid


def request_files(c: dict) -> dict[str, tuple[str, pathlib.Path]]:
    """Every request by ID: (lane, file). Reclaimed ones are in the coordinator's folder."""
    n = ch.N(c)
    out = {p.stem: ("", p) for p in (ch.channel_dir(c) / n["coordinator"] / n["taken"]).glob("*.md")}
    for a in c["agent"]:
        for folder in ("archive", "inbox", "working"):
            out |= {p.stem: (a["lane"], p) for p in ch.lane_dir(c, a["lane"], folder).glob("*.md")}
    return out


def result_files(c: dict) -> dict[str, tuple[str, pathlib.Path]]:
    return {ch.result_id(c, p): (a["lane"], p) for a in c["agent"]
            for p in ch.lane_dir(c, a["lane"], "results").glob(f"*{ch.N(c)['result_suffix']}")}


def log_entries(c: dict) -> list[dict]:
    """The log as {time, who, id, text}; id is empty on lines about no particular request."""
    out = []
    for line in ch.read(ch.channel_dir(c) / ch.N(c)["log"]).splitlines():
        m = LOG_LINE.match(line)
        if not m:
            continue
        who, _, rest = m.group(2).partition(" · ")
        rid, _, after = rest.partition(" · ")
        has_id = bool(ch.REQUEST_ID.fullmatch(rid))
        out.append({"time": m.group(1), "who": who, "id": rid if has_id else "", "text": after if has_id else rest})
    return out


def reviewed(c: dict, results: dict, log: list[dict]) -> set[str]:
    """Results whose last word in the log is the reviewer's (ACCEPT / FIX), not the lane's (DONE …)."""
    verdict = tuple(w[k] for w in ch.WORDS.values() for k in ("ACCEPT", "FIX"))
    report = tuple(w[k] for w in ch.WORDS.values() for k in ("DONE", "PARTIAL", "STOPPED"))
    out: set[str] = set()
    for e in log:
        if not e["id"]:
            continue
        # A reviewer may have logged a shortened ID; it counts unless it is some other request's full ID.
        ids = {e["id"]} if e["id"] in results or ch.id_exists(ch.channel_dir(c), e["id"]) else \
            {rid for rid in results if rid.startswith(e["id"])}
        if e["text"].startswith(verdict):
            out |= ids
        elif e["text"].startswith(report):
            out -= ids
    return out


def state(c: dict, efforts: dict[str, str]) -> dict:
    root, language, n = ch.channel_dir(c), ch.lang(c), ch.N(c)
    requests, results, log = request_files(c), result_files(c), log_entries(c)

    def card(p: pathlib.Path, queued: bool) -> dict:
        text = ch.read(p)
        holds, prereq = ch.prerequisite_holds(root, language, text) if queued else (True, "")
        w = ch.WORDS[language]
        return {"id": p.stem, "title": title_of(text, p.stem), "waits_for": "" if holds else title_of(ch.read(requests[prereq][1]), prereq) if prereq in requests else prereq,
                "urgent": ch.request_field(text, w["priority"]).lower() == w["urgent"]}

    lanes = []
    for a in c["agent"]:
        x = ch.lane_state(c, a)
        beat = re.sub(r"^\d{4}-\d\d-\d\d \d\d:\d\d\s*", "", x["heartbeat"])
        budget = None
        if a["type"] == "script":
            try:
                spent = float(json.loads(ch.read(ch.lane_dir(c, a["lane"], "budget")) or "{}").get("spent_usd", 0))
            except (ValueError, AttributeError, TypeError):
                spent = 0.0
            budget = {"spent": spent, "cap": a.get("budget_usd", 20)}
        lanes.append({"lane": a["lane"], "agent": a["name"], "type": a["type"], "heartbeat": beat, "age": x["age"],
                      "stalled": x["stalled"], "budget": budget, "effort": efforts.get(a["lane"]),
                      **{f: [card(p, f == "inbox") for p in sorted(ch.lane_dir(c, a["lane"], f).glob("*.md"))]
                         for f in ("inbox", "working")}})
    done = reviewed(c, results, log)
    names = {a["lane"]: a["name"] for a in c["agent"]}
    pending = [{"id": rid, "lane": lane, "agent": names[lane], "status": ch.result_status(p),
                "title": title_of(ch.read(requests[rid][1]), rid) if rid in requests else rid,
                "_m": p.stat().st_mtime}
               for rid, (lane, p) in results.items() if rid not in done]
    pending.sort(key=lambda x: x.pop("_m"))
    stop = root / n["stop"]
    lock = root / n["lock"]
    return {"project": c["project"]["name"], "language": language, "coordinator": c["coordinator"]["name"],
            "queue_limit": ch.rules(c)["queue_limit"],
            "stop": (ch.read(stop).strip() or "on") if stop.exists() else None,
            "lock": {"resource": ch.rules(c)["lock"]["resource"], "holder": ch.read(lock).strip() if lock.exists() else ""}
            if ch.rules(c)["lock"]["enabled"] else None,
            "lanes": lanes, "pending": pending, "log": log[-LOG_LINES:][::-1],
            "taken": len(list((root / n["coordinator"] / n["taken"]).glob("*.md")))}


def item(c: dict, rid: str) -> dict:
    requests, results = request_files(c), result_files(c)
    if rid not in requests and rid not in results:
        raise Refused(404, "unknown_id")
    lane, req = requests.get(rid, ("", None))
    out = {"id": rid, "lane": lane, "title": rid, "request": "", "result": "", "status": "", "reviewed": False}
    if req:
        out["request"] = ch.read(req)
        out["title"] = title_of(out["request"], rid)
    if rid in results:
        out["lane"], p = results[rid]
        out |= {"result": ch.read(p), "status": ch.result_status(p),
                "reviewed": rid in reviewed(c, results, log_entries(c))}
    return out


# ─────────────────────────────── acting ──────────────────────────────

def one_line(value) -> str:
    return " ".join(str(value or "").split())


def refuse_if_stopped(c: dict) -> None:
    if (ch.channel_dir(c) / ch.N(c)["stop"]).exists():
        raise Refused(409, "stopped")


def open_request(c: dict, lane: str, title: str, sections: dict[int, str], priority="normal", after=None) -> str:
    refuse_if_stopped(c)
    limit = ch.rules(c)["queue_limit"]
    if ch.count(ch.lane_dir(c, lane, "inbox")) >= limit:
        raise Refused(409, "queue_full", limit=limit)
    name = ch.slug(title)[:40].strip("-")
    return ch.new_request(c, lane, name, title, USER[ch.lang(c)], priority, after, sections=sections).stem


def do_request(c: dict, body: dict) -> dict:
    lane, title, goal = one_line(body.get("lane")), one_line(body.get("title")), str(body.get("goal") or "").strip()
    given = body.get("acceptance")
    acceptance = [one_line(x) for x in given if one_line(x)] if isinstance(given, list) else []
    if lane not in {a["lane"] for a in c["agent"]}:
        raise Refused(404, "unknown_lane")
    for field, value in (("title", title), ("goal", goal), ("acceptance", acceptance)):
        if not value:
            raise Refused(400, "missing_field", field=field)
    priority = "urgent" if body.get("priority") == "urgent" else "normal"
    after = one_line(body.get("after"))
    if after and not ch.id_exists(ch.channel_dir(c), after):
        raise Refused(404, "unknown_id")
    done = f"{after} {ch.WORDS[ch.lang(c)]['DONE']}" if after else None
    return {"id": open_request(c, lane, title, {0: goal, 3: "\n".join(f"- {x}" for x in acceptance)}, priority, done)}


def do_review(c: dict, body: dict) -> dict:
    rid, note, language = one_line(body.get("id")), str(body.get("note") or "").strip(), ch.lang(c)
    if rid not in result_files(c):
        raise Refused(404, "unknown_id")
    words, fix_id = ch.WORDS[language], None
    if body.get("verdict") == "ACCEPT":
        status = words["ACCEPT"]
    elif body.get("verdict") == "FIX":
        if not note:
            raise Refused(400, "note_required")
        x = item(c, rid)
        fix_id = open_request(c, x["lane"], FIX_TITLE[language].format(title=x["title"]),
                              {0: note, 1: rid, 3: FIX_ACCEPTANCE[language].format(id=rid)})
        status = f"{words['FIX']} → {fix_id}"
    else:
        raise Refused(400, "missing_field", field="verdict")
    ch.append_log(c, " · ".join(x for x in (USER[language], rid, status, one_line(note)) if x))
    return {"fix_id": fix_id}


def run(c: dict, command, **args) -> dict:
    code = command(c, types.SimpleNamespace(by=USER[ch.lang(c)], **args))
    if code:
        raise Refused(409, "failed")
    return {}


def do_reclaim(c: dict, body: dict) -> dict:
    a = next((a for a in c["agent"] if a["lane"] == body.get("lane")), None)
    if not a:
        raise Refused(404, "unknown_lane")
    if not ch.lane_state(c, a)["stalled"]:
        raise Refused(409, "not_stalled")
    return run(c, ch.cmd_reclaim, lane=a["lane"], id=[], force=False)


def do_stop(c: dict, body: dict, runner: agents.Runner) -> dict:
    out = run(c, ch.cmd_stop, reason=one_line(body.get("reason")) or None)
    runner.stop()   # an agent started from this panel can be ended at once; the lanes stop at their next step
    return out


ACTIONS = {
    "/api/request": lambda c, body, runner: do_request(c, body),
    "/api/review": lambda c, body, runner: do_review(c, body),
    "/api/reclaim": lambda c, body, runner: do_reclaim(c, body),
    "/api/stop": do_stop,
    "/api/resume": lambda c, body, runner: run(c, ch.cmd_resume),
    "/api/effort": lambda c, body, runner: runner.set_effort(c, body.get("lane"), body.get("effort")),
    "/api/chat/send": lambda c, body, runner: runner.send(c, body),
    "/api/chat/stop": lambda c, body, runner: runner.stop(str(body.get("id"))),
}


# ─────────────────────────────── server ──────────────────────────────

class Handler(BaseHTTPRequestHandler):
    server: "Server"
    protocol_version = "HTTP/1.1"
    timeout = 30

    def log_message(self, *args):
        pass

    def answer(self, status: int, body: bytes, kind: str, **headers) -> None:
        self.send_response(status)
        for k, v in {"Content-Type": kind, "Content-Length": str(len(body)), "Cache-Control": "no-store",
                     "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", **headers}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def answer_json(self, status: int, data: dict) -> None:
        self.answer(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def check_caller(self) -> None:
        """Whoever has the key, if there is one. Without a key only this computer can connect, and the Host
        check stops a website that points its own name at it."""
        if self.server.key:
            given = self.headers.get("Authorization", "").encode("utf-8", "replace")
            if not hmac.compare_digest(given, f"Bearer {self.server.key}".encode()):
                raise Refused(401, "need_key")
            return
        name = urllib.parse.urlsplit(f"//{self.headers.get('Host', '')}").hostname
        if name not in LOCAL_NAMES:
            raise Refused(403, "wrong_address")

    def check_action(self) -> None:
        """A website can send a form here without asking, but not JSON, and the browser names it in Origin."""
        origin = self.headers.get("Origin")
        if self.headers.get_content_type() != "application/json" or \
                (origin and urllib.parse.urlsplit(origin).netloc != self.headers.get("Host")):
            raise Refused(403, "wrong_address")

    def handle_with(self, fn) -> None:
        try:
            fn()
        except Refused as e:
            self.close_connection = True   # the body may be unread
            self.answer_json(e.status, e.body)
        except (OSError, ValueError) as e:
            self.close_connection = True
            self.answer_json(500, {"error": "failed", "detail": str(e)})

    def do_GET(self) -> None:
        def go():
            url = urllib.parse.urlsplit(self.path)
            if not (self.server.key and url.path in FILES):   # the page itself holds nothing; it asks for the key
                self.check_caller()
            if url.path in FILES:
                name, kind = FILES[url.path]
                self.answer(200, (PAGES / name).read_bytes(), f"{kind}; charset=utf-8", **{"Content-Security-Policy": POLICY})
            elif url.path == "/api/state":
                c = load(self.server.config)
                self.answer_json(200, state(c, self.server.runner.efforts(c)))
            elif url.path == "/api/chats":
                self.answer_json(200, self.server.runner.overview(load(self.server.config)))
            elif url.path == "/api/chat":
                q = urllib.parse.parse_qs(url.query)
                self.answer_json(200, self.server.runner.show(load(self.server.config), q.get("id", [""])[0], q.get("version", [""])[0]))
            elif url.path == "/api/item":
                rid = urllib.parse.parse_qs(url.query).get("id", [""])[0]
                self.answer_json(200, item(load(self.server.config), rid))
            else:
                raise Refused(404, "not_found")
        self.handle_with(go)

    def do_POST(self) -> None:
        def go():
            self.check_caller()
            self.check_action()
            action = ACTIONS.get(self.path)
            if not action:
                raise Refused(404, "not_found")
            try:
                size = int(self.headers.get("Content-Length", ""))
                body = json.loads(self.rfile.read(size)) if 0 <= size <= MAX_BODY else None
            except ValueError:
                body = None
            if not isinstance(body, dict):
                raise Refused(400, "bad_request")
            with self.server.writing:
                self.answer_json(200, action(load(self.server.config), body, self.server.runner))
        self.handle_with(go)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"   # on Windows it would let two panels share one port

    def __init__(self, address, config: pathlib.Path, key: str | None):
        super().__init__(address, Handler)
        self.config, self.key = config, key
        self.runner = agents.Runner()
        self.writing = threading.Lock()   # one change at a time: IDs and the queue limit are check-then-write

    def server_close(self) -> None:
        super().server_close()
        self.runner.stop()   # leave no agent working behind a closed panel


def private_address(host: str) -> str:
    """The IPv4 address to listen on. Only this computer, a home network or a VPN: never the open internet."""
    try:
        address = ipaddress.ip_address(socket.gethostbyname(host))
    except (OSError, UnicodeError) as e:
        raise ValueError(f"{host} is not an address of this computer") from e
    if address.is_unspecified or address.is_global or address.is_multicast:
        raise ValueError(f"{host} would open the panel to the internet or to every network at once. Give this "
                         "computer's VPN address, for example: --host $(tailscale ip -4)")
    return str(address)


def load_key(path: pathlib.Path, new: bool = False) -> str:
    """The panel's key; made on first use, in a file only this user can read."""
    path = path.expanduser()
    if new:
        path.unlink(missing_ok=True)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="ascii") as f:
            f.write(secrets.token_hex(10) + "\n")
    key = ch.read(path).strip()
    if not re.fullmatch(r"[0-9a-f]{20,}", key):
        raise ValueError(f"{path} holds no usable key. Make a new one with --new-key")
    return key


def make_server(config: pathlib.Path, port: int = 8765, host: str = "127.0.0.1", key: str | None = None) -> Server:
    address = private_address(host)
    if not key and not ipaddress.ip_address(address).is_loopback:
        raise ValueError("other devices may connect only with a key")
    return Server((address, port), pathlib.Path(config), key)


def has_desktop() -> bool:
    return not sys.platform.startswith("linux") or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="topo ui", description="The channel as a control panel in your browser.")
    ap.add_argument("--config", type=pathlib.Path, default=ch.DEFAULT_CONFIG, help="topography.toml")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1", help="this computer's VPN address, to open the panel from other "
                    "devices with a key (default: this computer only)")
    ap.add_argument("--new-key", action="store_true", help="with --host: replace the key; devices with the old one are out")
    ap.add_argument("--no-browser", action="store_true", help="only print the address")
    a = ap.parse_args()
    config = a.config.expanduser().resolve()
    try:
        ch.require_channel(ch.load_config(config))
    except (ch.ConfigError, ValueError) as e:
        print(f"topo ui: {e}", file=sys.stderr)
        return 3
    try:
        remote = not ipaddress.ip_address(private_address(a.host)).is_loopback
        if a.new_key and not remote:
            raise ValueError("--new-key goes with --host: on this computer alone the panel needs no key")
        key = load_key(KEY_FILE, a.new_key) if remote else None
        server = make_server(config, a.port, a.host, key)
    except ValueError as e:
        print(f"topo ui: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"topo ui: can't listen on {a.host}, port {a.port} ({e.strerror}). If the port is taken, pick another: "
              f"--port {a.port + 1}", file=sys.stderr)
        return 1
    url = f"http://{a.host}:{server.server_address[1]}/"
    if key and sys.stdout.isatty():
        print(f"Control panel: {url}#key={key}\nOpen this link once on each device; it holds the key, so don't share it.")
    elif key:   # a service's output ends up in a log: keep the key out of it
        print(f"Control panel: {url}\nThe key it asks for is in {KEY_FILE.expanduser()}")
    else:
        print(f"Control panel: {url}\nOnly this computer can open it.")
    print("Ctrl+C stops it.", flush=True)
    url += f"#key={key}" if key else ""
    if has_desktop() and not a.no_browser:
        webbrowser.open(url)
    # `systemctl stop` and closing the terminal must end a running agent too, as Ctrl+C does.
    for name in ("SIGTERM", "SIGHUP"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), signal.default_int_handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
