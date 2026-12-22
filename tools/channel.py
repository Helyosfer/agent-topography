#!/usr/bin/env python3
"""channel.py — set up and run a multi-agent file channel from topography.toml.

Python 3.11+ standard library only. Works on Windows, macOS and Linux.

  python tools/channel.py init     [--layout starter|two-agents|five-agents] [--language en|tr] [--yes]
  python tools/channel.py setup    [--config topography.toml] [--refresh] [--dry-run]
  python tools/channel.py status   [--config …]
  python tools/channel.py request  --lane codex --name short-name --title "Title" [--sender claude] [--priority urgent] [--after <id>]
  python tools/channel.py watch    [--id <id> …] [--lane …] [--hours 12]
  python tools/channel.py lock     status | acquire --agent codex --id <id> | release --agent codex [--force]
  python tools/channel.py stop     [--reason "…"]   ·   resume
  python tools/channel.py reclaim  --lane codex [--id <id> …] [--force]
  python tools/channel.py doctor

init     Writes a new topography.toml in the current folder from an example (asks a few questions).
setup    Creates the folders, the channel README, every lane's instructions and the kickoff texts.
         Never overwrites an existing file. --refresh regenerates only files that still carry the
         "generated" marker (delete the marker line from a file you edited by hand to protect it).
         The log, handoff notes, heartbeats, requests and results are never touched.
status   Shows each lane's queue, heartbeat and the lock.
request  Opens an empty request with a correct ID (respecting the queue limit) and logs it.
watch    The coordinator's watcher. Exits 0 when a new result arrives, 2 when an agent's heartbeat
         has stalled while work is waiting, 1 on timeout.
lock     Lock for a shared heavy resource: acquire (exit 1 if busy), release, status.
stop     Kill switch: writes STOP.txt; every agent takes nothing new and reports at its next step.
reclaim  Moves a stalled lane's waiting requests to coordinator/taken/ for the coordinator to do.
doctor   Checks the usual setup mistakes (API billing trap, channel inside the repo, missing hook …).

The generated text and the folder names follow `language` in the config ("en" or "tr").
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import tomllib
import unicodedata

HERE = pathlib.Path(__file__).resolve().parent
# Two layouts: a clone of the repo (tools/channel.py, templates/ next to tools/) or the installed
# package (agent_topography/channel.py with templates/ inside it). Everything below works in both.
PACKAGED = (HERE / "templates").is_dir()
ROOT = HERE if PACKAGED else HERE.parent
TEMPLATES = ROOT / "templates"
EXAMPLES = ROOT / "examples"
STARTER = ROOT / ("starter.toml" if PACKAGED else "topography.toml")
# The config in the current folder wins; a clone falls back to the repo's own topography.toml.
_CWD_CONFIG = pathlib.Path.cwd() / "topography.toml"
DEFAULT_CONFIG = _CWD_CONFIG if (_CWD_CONFIG.exists() or PACKAGED) else ROOT / "topography.toml"
LANE_TYPES = ("implementer", "read-only", "research", "script")
LANGUAGES = ("en", "tr")


def tool_command(tool: str) -> str:
    """How generated documents tell agents to run a tool: `topo …` when installed, else the script path."""
    if PACKAGED:
        sub = "" if tool == "channel" else f" {tool}"
        found = shutil.which("topo")
        own_bin = pathlib.Path(sys.executable).resolve().parent
        # pipx / `uv tool install` put a `topo` shim in a folder of its own (~/.local/bin): that stays.
        # The interpreter's own bin folder is on PATH only inside a venv or a uvx run: it does not.
        if found and pathlib.Path(found).resolve().parent != own_bin:
            return f"topo{sub}"
        if "archive-v" in pathlib.Path(sys.prefix).as_posix():   # a throwaway uvx environment
            return f"uvx --from git+https://github.com/Helyosfer/agent-topography topo{sub}"
        exe = pathlib.Path(sys.executable).as_posix()
        return f"{exe} -m agent_topography" + ("" if tool == "channel" else f" {tool}")
    script = {"channel": "channel.py", "guard": "guard.py", "worker": "api-worker.py"}[tool]
    python = "python" if shutil.which("python") or not shutil.which("python3") else "python3"
    return f"{python} {(ROOT / 'tools' / script).as_posix()}"

# Channel vocabulary per language. Folder and file names are part of the protocol:
# every tool (channel.py, api-worker.py) reads them from here.
NAMES = {
    "en": {
        "log": "LOG.md", "lock": "LOCK.txt", "coordinator": "coordinator", "handoff": "handoff.md",
        "start": "START.md", "instructions": "INSTRUCTIONS.md", "heartbeat": "heartbeat.txt",
        "inbox": "inbox", "working": "working", "results": "results", "archive": "archive",
        "drafts": "drafts", "sources": "sources", "stop": "STOP.txt", "taken": "taken", "budget": "budget.json", "result_suffix": ".RESULT.md",
        "marker": "<!-- generated from topography.toml · delete this line if you edit the file by hand; "
                  "otherwise `channel.py setup --refresh` rewrites it from the config -->",
        "types": {"implementer": "implementer", "read-only": "read-only", "research": "research",
                  "script": "script worker"},
        "log_title": "# Channel log (append only, never delete)",
        "log_setup": "channel set up",
        "log_request": "request → {agent} · {title}",
        "log_stale_lock": "stale lock removed (owner {owner}; no matching process)",
        "log_stop": "STOP switch on: {reason}", "log_resume": "STOP switch off",
        "stop_default": "stopped by the user",
        "log_reclaim": "reclaimed from {lane} (no heartbeat): {ids}",
        "hb_not_started": "not started",
        "none": "- (none)",
        "request": ("# REQUEST {id} · {title}\n"
                    "- From: {sender}   - To: {agent}{cc}   - Priority: {priority}\n"
                    "- Prerequisite: {after}\n\n"
                    "## Goal\n\n## Read first (optional: a past commit or file that solved the same kind of problem)\n\n"
                    "## Steps\n1. \n\n## Acceptance criteria (measurable where possible)\n- \n\n"
                    "## Invariants (must come out exactly the same)\n- \n\n## Limits\n\n"
                    "## DO-NOT-TOUCH list\n- (none)\n\n## Output\nResult format from the channel README.\n"),
        "cc": "   - Cc: {coordinator}", "no_prereq": "none",
        "priority": {"normal": "normal", "urgent": "urgent"},
    },
    "tr": {
        "log": "GUNLUK.md", "lock": "KILIT.txt", "coordinator": "koordinator", "handoff": "devir.md",
        "start": "BASLAT.md", "instructions": "TALIMAT.md", "heartbeat": "nabiz.txt",
        "inbox": "istek", "working": "isleniyor", "results": "sonuc", "archive": "arsiv",
        "drafts": "taslak", "sources": "kaynak", "stop": "DUR.txt", "taken": "alinan", "budget": "butce.json", "result_suffix": ".SONUC.md",
        "marker": "<!-- topography.toml'dan üretildi · elle düzenlersen bu satırı sil; "
                  "yoksa `channel.py setup --refresh` dosyayı ayara göre yeniden yazar -->",
        "types": {"implementer": "uygulayıcı", "read-only": "salt okuma", "research": "araştırma",
                  "script": "betik işçi"},
        "log_title": "# Kanal günlüğü (yalnız sona eklenir, silinmez)",
        "log_setup": "kanal kuruldu",
        "log_request": "istek → {agent} · {title}",
        "log_stale_lock": "bayat kilit silindi (sahibi {owner}; eşleşen süreç yoktu)",
        "log_stop": "DUR anahtarı açık: {reason}", "log_resume": "DUR anahtarı kapandı",
        "stop_default": "kullanıcı durdurdu",
        "log_reclaim": "{lane} şeridinden geri alındı (nabız yok): {ids}",
        "hb_not_started": "henuz baslamadi",
        "none": "- (yok)",
        "request": ("# İSTEK {id} · {title}\n"
                    "- Gönderen: {sender}   - Alıcı: {agent}{cc}   - Öncelik: {priority}\n"
                    "- Ön koşul: {after}\n\n"
                    "## Amaç\n\n## Önce oku (isteğe bağlı: aynı türden sorunu çözmüş bir commit ya da dosya)\n\n"
                    "## Yapılacaklar\n1. \n\n## Kabul ölçütleri (mümkünse ölçülebilir)\n- \n\n"
                    "## Değişmezler (aynen kalmalı)\n- \n\n## Sınırlar\n\n"
                    "## DOKUNMA LİSTESİ\n- (yok)\n\n## Çıktı\nREADME sonuç biçimi.\n"),
        "cc": "   - Bilgi: {coordinator}", "no_prereq": "yok",
        "priority": {"normal": "normal", "urgent": "acil"},
    },
}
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
# Heartbeats that never count as "stalled": quota window, not started, deliberately stopped (both languages).
QUIET_HEARTBEAT = re.compile(r"limit|not started|henuz|stopped|durdu", re.I)
REQUEST_ID = re.compile(r"\b\d{8}-\d{4}-\S+")


# ─────────────────────────────── config ──────────────────────────────

class ConfigError(Exception):
    pass


def expand(s: str) -> pathlib.Path:
    s = os.path.expandvars(os.path.expanduser(s))
    if os.name == "nt":  # Git Bash style /c/Users/... → C:/Users/...
        s = re.sub(r"^/([a-zA-Z])/", lambda m: m.group(1).upper() + ":/", s)
    return pathlib.Path(s).resolve()


def posix(p) -> str:
    """Paths in generated documents use forward slashes on every OS (Windows accepts them)."""
    return pathlib.Path(p).as_posix()


def load_config(path: pathlib.Path) -> dict:
    path = pathlib.Path(path)
    if not path.exists():
        raise ConfigError(f"Config file not found: {path}\n"
                          f"Start from topography.toml in the repo, or pass --config with an example "
                          f"(examples/two-agents.toml, examples/five-agents.toml).")
    with open(path, "rb") as f:
        try:
            c = tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise ConfigError(f"Could not parse {path}: {e}") from None
    c["_file"] = path.resolve()
    validate(c)
    return c


def validate(c: dict) -> None:
    errors = []
    if c.get("language", "en") not in LANGUAGES:
        errors.append(f"language must be one of: {', '.join(LANGUAGES)}")
    for section, fields in {"project": ("name", "repo", "channel"), "coordinator": ("name",)}.items():
        if section not in c:
            errors.append(f"[{section}] section is missing")
            continue
        for field in fields:
            if not str(c[section].get(field, "")).strip():
                errors.append(f"[{section}] {field} is empty")
    agents = c.get("agent", [])
    if not agents:
        errors.append("At least one [[agent]] is required")
    seen = set()
    for i, a in enumerate(agents, 1):
        name = a.get("name") or f"#{i}"
        lane = a.get("lane", "")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", lane):
            errors.append(f"agent {name}: lane may only contain lowercase letters, digits and dashes ('{lane}')")
        if lane in seen or lane in ("coordinator", "koordinator", "sources", "kaynak"):
            errors.append(f"agent {name}: lane '{lane}' is taken (duplicate or reserved)")
        seen.add(lane)
        if a.get("stop_with") and a["stop_with"] not in {x.get("lane") for x in agents}:
            errors.append(f"agent {name}: stop_with names an unknown lane '{a['stop_with']}'")
        if a.get("type") not in LANE_TYPES:
            errors.append(f"agent {name}: type must be one of: {', '.join(LANE_TYPES)}")
    if errors:
        raise ConfigError("Problems in the config file:\n  - " + "\n  - ".join(errors))


def lang(c: dict) -> str:
    return c.get("language", "en")


def N(c: dict) -> dict:
    return NAMES[lang(c)]


def rules(c: dict) -> dict:
    r = {"quota_threshold": 90, "queue_limit": 2, "heartbeat_minutes": 30, "context_threshold": 35,
         "context_limit": 40, "placeholder_email": "agent@example.org", "test_command": "",
         "red_lines": [], "protected_files": []}
    r.update(c.get("rules", {}))
    r["lock"] = {"enabled": False, "resource": "", "process_pattern": ""} | r.get("lock", {})
    return r


def channel_dir(c: dict) -> pathlib.Path:
    return expand(c["project"]["channel"])


def lane_dir(c: dict, lane: str, sub: str = "") -> pathlib.Path:
    d = channel_dir(c) / lane
    return d / N(c)[sub] if sub else d


# ───────────────────────────── templates ─────────────────────────────

def fill(text: str, values: dict, tidy: bool = True) -> str:
    def sub(m: re.Match) -> str:
        key = m.group(1)
        if key not in values:
            raise KeyError(f"Unknown template field: {{{{{key}}}}}")
        return str(values[key])
    text = re.sub(r"\{\{(\w+)\}\}", sub, text)
    if not tidy:
        return text
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def template(c: dict, name: str) -> str:
    return (TEMPLATES / lang(c) / name).read_text(encoding="utf-8")


def bullets(c: dict, items) -> str:
    return "\n".join(f"- {x}" for x in items) if items else N(c)["none"]


def type_parts(c: dict, lane_type: str) -> dict:
    """templates/<lang>/instructions/<type>.md: a 'role:' line, a 'loop:' block, a 'rules:' block."""
    text = template(c, f"instructions/{lane_type}.md")
    m = re.match(r"role:\s*(.+?)\nloop:\n(.*?)\nrules:\n(.*)", text, re.S)
    if not m:
        raise ConfigError(f"templates/{lang(c)}/instructions/{lane_type}.md is malformed")
    return {"role": m.group(1).strip(), "loop": m.group(2).rstrip(), "rules": m.group(3).strip()}


def common_values(c: dict) -> dict:
    p, k, r = c["project"], c["coordinator"], rules(c)
    ch = channel_dir(c)
    lock = r["lock"]
    tr = lang(c) == "tr"
    lock_rule = ""
    if lock["enabled"]:
        cmd = f"{tool_command('channel')} lock"
        cfg = f"--config {posix(c['_file'])}"
        if tr:
            lock_rule = (f"- **Kilit ({lock['resource']}):** başlatmadan önce `{cmd} acquire {cfg} --agent {{AGENT}} "
                         f"--id <kimlik>` çalıştır; çıkış 0 değilse dakikada bir yeniden dene. İş bitince "
                         f"`{cmd} release {cfg} --agent {{AGENT}}`. Elle: `{posix(ch / N(c)['lock'])}` yok ve "
                         f"`{lock['process_pattern']}` ile eşleşen süreç yokken başla. **Başkasının sürecini asla kapatma.**")
        else:
            lock_rule = (f"- **Lock ({lock['resource']}):** before starting it, run `{cmd} acquire {cfg} --agent {{AGENT}} "
                         f"--id <id>`; if the exit code is not 0, retry every minute. When done: "
                         f"`{cmd} release {cfg} --agent {{AGENT}}`. By hand: start only when `{posix(ch / N(c)['lock'])}` "
                         f"does not exist and no process matches `{lock['process_pattern']}`. "
                         f"**Never kill another agent's process.**")
    protected = ""
    if r["protected_files"]:
        files = ", ".join(f"`{x}`" for x in r["protected_files"])
        protected = (f"- **Dokunulmaz dosyalar** (işin başında ve sonunda SHA256 karşılaştır, değişmemeli): {files}" if tr
                     else f"- **Protected files** (compare SHA256 at the start and end of every task; must not change): {files}")
    return {
        "generated": N(c)["marker"],
        "project_name": p["name"], "project_description": p.get("description", ""),
        "repo": posix(expand(p["repo"])), "channel": posix(ch),
        "coordinator_name": k["name"], "coordinator_tool": k.get("tool", ""),
        "quota_threshold": r["quota_threshold"], "queue_limit": r["queue_limit"],
        "heartbeat_minutes": r["heartbeat_minutes"], "context_threshold": r["context_threshold"],
        "context_limit": r["context_limit"], "placeholder_email": r["placeholder_email"],
        "test_command": r["test_command"] or ("(test komutu tanımlı değil)" if tr else "(no test command configured)"),
        "red_lines": bullets(c, r["red_lines"]),
        "lock_rule": lock_rule, "protected": protected,
        "channel_cmd": tool_command("channel"), "worker_cmd": tool_command("worker"),
        "config": posix(c["_file"]),
        "stop_file": posix(ch / N(c)["stop"]),
    }


def channel_tree(c: dict) -> str:
    n = N(c)
    tr = lang(c) == "tr"
    rows = [f"{channel_dir(c).name}/",
            f"  README.md          {'bu dosya' if tr else 'this file'}",
            f"  {n['log']:<18} {'ortak günlük: yalnız sona eklenir' if tr else 'shared log: append only'}"]
    if rules(c)["lock"]["enabled"]:
        rows.append(f"  {n['lock']:<18} {'paylaşılan kaynağın kilidi (yoksa serbest)' if tr else 'shared resource lock (absent = free)'}")
    rows.append(f"  {n['coordinator'] + '/':<18} {n['handoff']} · {n['start']}")
    for a in c["agent"]:
        extra = {"read-only": f" {n['drafts']}/", "script": f" {n['budget']}"}.get(a["type"], "")
        rows.append(f"  {a['lane'] + '/':<18} {n['instructions']} {n['heartbeat']} {n['inbox']}/ {n['working']}/ "
                    f"{n['results']}/ {n['archive']}/{extra}")
    if any(a["type"] == "research" for a in c["agent"]):
        rows.append(f"  {n['sources'] + '/':<18} {'açık lisanslı indirilen dosyalar' if tr else 'openly licensed downloads'}")
    return "\n".join(rows)


def role_table(c: dict) -> str:
    k, n, tr = c["coordinator"], N(c), lang(c) == "tr"
    sub = (f" · {'alt ajanlar' if tr else 'sub-agents'}: {k['subagents']}") if k.get("subagents") else ""
    coord_role = ("İşi böler, istek yazar, her sonucu denetler (KABUL / DÜZELT), son karar" if tr
                  else "Splits work, writes requests, reviews every result (ACCEPT / FIX), final call")
    rows = [f"| **{k['name']}** ({'koordinatör' if tr else 'coordinator'}) | {k.get('tool', '')} · {k.get('model', '')} | "
            f"{k.get('quota', '')} | {coord_role}{sub} | `{n['coordinator']}/` |"]
    for a in c["agent"]:
        tasks = "; ".join(a.get("tasks", [])) or n["types"][a["type"]]
        rows.append(f"| **{a['name']}** ({n['types'][a['type']]}) | {a.get('tool', '')} · {a.get('model', '')} | "
                    f"{a.get('quota', '')} | {tasks} | `{a['lane']}/` |")
    return "\n".join(rows)


def agent_values(c: dict, a: dict, common: dict) -> dict:
    tr = lang(c) == "tr"
    v = dict(common)
    v.update({
        "agent_name": a["name"], "agent_tool": a.get("tool", ""), "agent_model": a.get("model", ""),
        "agent_quota": a.get("quota", ""), "lane": a["lane"], "lane_path": posix(lane_dir(c, a["lane"])),
        "tasks": bullets(c, a.get("tasks", [])), "poll_minutes": a.get("poll_minutes", 5),
        "budget": a.get("budget_usd", 20),
    })
    v["lock_rule"] = common["lock_rule"].replace("{AGENT}", a["lane"])
    wt = c["coordinator"].get("worktree", "")
    v["worktree_rule"] = ""
    if wt:
        v["worktree_rule"] = (f"- `{posix(expand(wt))}` {c['coordinator']['name']}'un çalışma ağacıdır; oraya yazma." if tr
                              else f"- `{posix(expand(wt))}` is {c['coordinator']['name']}'s worktree; never write there.")
    extra = list(a.get("extra_rules", []))
    if a.get("stop_with"):
        hb = posix(lane_dir(c, a["stop_with"]) / N(c)["heartbeat"])
        extra.insert(0, (f"`{hb}` 'limit' ya da 'durdu' diyorsa ve ön koşulu tutan isteğin kalmadıysa dur; "
                         f"nabzına `durdu · {a['stop_with']} bekleniyor` yaz (aynı kota ya da aynı iş zinciri)") if tr else
                     (f"If `{hb}` says 'limit' or 'stopped' and you have no request whose prerequisite holds, stop; "
                      f"write `stopped · waiting for {a['stop_with']}` to your heartbeat (shared quota or work chain)"))
    v["extra_rules"] = (("\n## Bu şeride özel kurallar\n\n" if tr else "\n## Rules for this lane\n\n")
                        + bullets(c, extra)) if extra else ""
    if a["type"] != "script":
        t = type_parts(c, a["type"])
        v["type_role"] = t["role"]
        v["type_loop"] = fill(t["loop"], v, tidy=False).rstrip() if t["loop"].strip() else ""
        v["type_rules"] = "\n" + fill(t["rules"], v)
    return v


def render(c: dict) -> dict[pathlib.Path, str]:
    """Everything setup writes: {path: content}."""
    ch, n, k = channel_dir(c), N(c), c["coordinator"]
    common = common_values(c)
    common["role_table"] = role_table(c)
    common["channel_tree"] = channel_tree(c)
    tr = lang(c) == "tr"
    common["subagent_clause"] = ((f" (alt ajanlar: {k['subagents']})" if tr else f" (sub-agents: {k['subagents']})")
                                 if k.get("subagents") else "")
    common["lanes"] = ", ".join(f"{a['lane']}: {a['name']}" for a in c["agent"])
    general = common | {"lock_rule": common["lock_rule"].replace("{AGENT}", "<lane>" if not tr else "<şerit>")}

    files = {
        ch / "README.md": fill(template(c, "channel-README.md"), general),
        ch / n["coordinator"] / n["start"]: fill(template(c, "start/coordinator.md"), common),
        ch / n["log"]: f"{n['log_title']}\n\n- {now()} · {k['name']} · {n['log_setup']}\n",
        ch / n["coordinator"] / n["handoff"]: fill(template(c, "handoff.md"), common),
    }
    for a in c["agent"]:
        v = agent_values(c, a, common)
        d = lane_dir(c, a["lane"])
        if a["type"] == "script":
            files[d / n["instructions"]] = fill(template(c, "instructions/script.md"), v)
        else:
            files[d / n["instructions"]] = fill(template(c, "instructions/common.md"), v)
            files[d / n["start"]] = fill(template(c, "start/lane.md"), v)
        files[d / n["heartbeat"]] = f"{now()} {n['hb_not_started']}\n"
    return files


def folders(c: dict) -> list[pathlib.Path]:
    ch, n = channel_dir(c), N(c)
    out = [ch / n["coordinator"], ch / n["coordinator"] / n["taken"]]
    for a in c["agent"]:
        out += [lane_dir(c, a["lane"], s) for s in ("inbox", "working", "results", "archive")]
        if a["type"] == "read-only":
            out.append(lane_dir(c, a["lane"], "drafts"))
        if a["type"] == "research":
            out.append(ch / n["sources"])
    return out


# ────────────────────────────── helpers ──────────────────────────────

def now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def read(p: pathlib.Path) -> str:
    try:
        return p.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return ""


def is_quiet(heartbeat: str) -> bool:
    """True if the lane says it is deliberately not working. A request ID in the line doesn't count:
    '…-fix-rate-limit working' is a lane at work."""
    return bool(QUIET_HEARTBEAT.search(REQUEST_ID.sub("", heartbeat)))


def slug(name: str) -> str:
    """An agent's name as the sender part of a request ID: 'Claude Code' → 'claude-code'."""
    plain = unicodedata.normalize("NFKD", name.replace("ı", "i").replace("İ", "i")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-") or "agent"


def id_exists(root: pathlib.Path, rid: str) -> bool:
    """Is there a request or a result with exactly this ID, in any lane or in coordinator/taken/?"""
    return any(next(root.glob(f"*/*/{glob.escape(rid)}{end}"), None)
               for end in (".md", *(n["result_suffix"] for n in NAMES.values())))


def id_matches(root: pathlib.Path, rid: str, wanted) -> bool:
    """Is `rid` one of the wanted IDs? A prefix is enough, unless it is itself a full ID:
    '…-fix-login' then means that request, not '…-fix-login-2'."""
    return any(rid == w or (rid.startswith(w) and not id_exists(root, w)) for w in wanted)


def result_id(c: dict, p: pathlib.Path) -> str:
    return p.name.removesuffix(N(c)["result_suffix"])


def result_status(p: pathlib.Path) -> str:
    """DONE / PARTIAL / STOPPED (in the channel's language) from a result's first line."""
    m = re.search(r"·\s*(\S+)", (read(p).splitlines() or [""])[0])
    return m.group(1) if m else ""


def request_field(text: str, label: str) -> str:
    m = re.search(rf"{re.escape(label)}:[ \t]*([^\n]*?)(?:\s{{3}}-|\n|$)", text)
    return m.group(1).strip() if m else ""


def prerequisite_holds(root: pathlib.Path, language: str, text: str) -> tuple[bool, str]:
    """(holds, prerequisite ID): a request may start once its prerequisite has a DONE result in any lane."""
    value = request_field(text, WORDS[language]["prereq"])
    if value.lower() in NO_PREREQ:
        return True, ""
    rid = value.split()[0].strip("`\"'")
    results = root.glob(f"*/{NAMES[language]['results']}/{glob.escape(rid)}{NAMES[language]['result_suffix']}")
    return any(result_status(p).upper().startswith(WORDS[language]["DONE"]) for p in results), rid


def next_request(root: pathlib.Path, language: str, lane: str) -> tuple[pathlib.Path | None, list[str]]:
    """The request a lane should take next (urgent first, then oldest, prerequisite met), and the
    prerequisites that hold back the ones before it."""
    w = WORDS[language]
    waiting_on = []
    queue = [(p, read(p)) for p in (root / lane / NAMES[language]["inbox"]).glob("*.md")]
    for p, text in sorted(queue, key=lambda q: (request_field(q[1], w["priority"]).lower() != w["urgent"], q[0].name)):
        holds, prereq = prerequisite_holds(root, language, text)
        if holds:
            return p, waiting_on
        waiting_on.append(prereq)
    return None, waiting_on


def hooks_dir(repo: pathlib.Path) -> tuple[pathlib.Path | None, bool]:
    """(the folder git runs this repository's hooks from, is it a custom core.hooksPath); None if not a repo."""
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    try:
        path = git("rev-parse", "--git-path", "hooks")
        custom = git("config", "core.hooksPath").returncode == 0
    except OSError:
        return None, False
    return (None if path.returncode else (repo / path.stdout.strip()).resolve()), custom


def append_log(c: dict, line: str) -> None:
    with open(channel_dir(c) / N(c)["log"], "a", encoding="utf-8") as f:
        f.write(f"- {now()} · {line}\n")


def processes() -> list[str]:
    try:
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True,
                                 errors="replace", check=True).stdout
            return [line.split('","')[0].strip('"') for line in out.splitlines() if line]
        if pathlib.Path("/proc/self/comm").exists():
            return linux_processes()
        out = subprocess.run(["ps", "-A", "-o", "comm="], capture_output=True, text=True, check=True).stdout
        return [pathlib.Path(s.strip()).name for s in out.splitlines() if s.strip()]
    except (OSError, subprocess.CalledProcessError):
        return []


def linux_processes() -> list[str]:
    """Process names from /proc. The kernel cuts them at 15 characters ('UnrealEditor-Cm'), so a name
    of that length is completed from the command line."""
    names = []
    for d in pathlib.Path("/proc").glob("[0-9]*"):
        try:
            name = (d / "comm").read_text(errors="replace").rstrip("\n")
            if len(name) == 15:
                args = (d / "cmdline").read_bytes().decode(errors="replace").split("\0")
                name = next((b for b in (a.rsplit("/", 1)[-1] for a in args) if b.startswith(name)), name)
            names.append(name)
        except OSError:   # the process ended meanwhile
            continue
    return names


def count(d: pathlib.Path) -> int:
    return len(list(d.glob("*.md")))


# ───────────────────────────── commands ──────────────────────────────

def cmd_setup(c: dict, args) -> int:
    ch = channel_dir(c)
    marker = N(c)["marker"]
    print(f"Channel: {ch}  (language: {lang(c)})\n")
    for d in folders(c):
        if not d.exists():
            print(f"  folder    {d.relative_to(ch.parent)}")
            if not args.dry_run:
                d.mkdir(parents=True, exist_ok=True)
    for p, content in render(c).items():
        rel = p.relative_to(ch.parent)
        if not p.exists():
            state = "created  "
        elif args.refresh and read(p).startswith(marker):
            if read(p) == content:
                continue
            state = "refreshed"
        else:
            if args.refresh:
                print(f"  kept      {rel}")
            continue
        print(f"  {state} {rel}")
        if not args.dry_run:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
    r = rules(c)
    todo = [str(x) for x in (c["project"].get("description", ""), r["test_command"], *r["red_lines"])
            if "<" in str(x) and ">" in str(x)]
    if todo:
        print("\nWarning: unfilled placeholders in the config:\n  - " + "\n  - ".join(todo))
    n = N(c)
    print("\nNext steps:"
          f"\n  1. Paste {ch / n['coordinator'] / n['start']} into the coordinator session."
          "\n  2. Paste each lane's start text into that agent once:"
          + "".join(f"\n     · {a['name']}: {lane_dir(c, a['lane']) / n['start']}" for a in c["agent"] if a["type"] != "script")
          + "".join(f"\n  3. Start the script worker: {tool_command('worker')} --config {c['_file']} "
                    f"--lane {a['lane']}" for a in c["agent"] if a["type"] == "script")
          + f"\n  Status: {tool_command('channel')} status --config {c['_file']}")
    return 0


def lane_state(c: dict, a: dict) -> dict:
    """One lane at a glance: queue sizes, heartbeat (first line), its age in minutes, and whether it stalled."""
    hb = lane_dir(c, a["lane"], "heartbeat")
    text = (read(hb).strip().splitlines() or [""])[0]
    age = int((time.time() - hb.stat().st_mtime) // 60) if hb.exists() else None
    inbox, working = (count(lane_dir(c, a["lane"], s)) for s in ("inbox", "working"))
    return {"inbox": inbox, "working": working,
            "results": len(list(lane_dir(c, a["lane"], "results").glob(f"*{N(c)['result_suffix']}"))),
            "heartbeat": text, "age": age,
            "stalled": bool(age is not None and age > rules(c)["heartbeat_minutes"] and inbox + working
                            and not is_quiet(text))}


def cmd_status(c: dict, args) -> int:
    ch, n = channel_dir(c), N(c)
    if not ch.exists():
        print(f"No channel at {ch}  →  run: channel.py setup")
        return 1
    print(f"Channel: {ch}\n")
    if (ch / n["stop"]).exists():
        print(f"⛔ STOP is on: {read(ch / n['stop']).strip()}  (channel.py resume)\n")
    print(f"{'lane':<12} {'agent':<14} {'inbox':>5} {'work':>5} {'done':>5}  {'heartbeat age':>13}  heartbeat")
    for a in c["agent"]:
        x = lane_state(c, a)
        age = "—" if x["age"] is None else f"{x['age']} min{' ⚠' if x['stalled'] else ''}"
        text = "(no heartbeat)" if x["age"] is None else x["heartbeat"]
        print(f"{a['lane']:<12} {a['name']:<14} {x['inbox']:>5} {x['working']:>5} {x['results']:>5}  {age:>13}  {text}")
    if rules(c)["lock"]["enabled"]:
        lk = ch / n["lock"]
        print(f"\nLock: {read(lk).strip() if lk.exists() else 'free'}")
    return 0


def require_channel(c: dict) -> None:
    if not channel_dir(c).is_dir():
        raise ValueError(f"No channel at {channel_dir(c)}  →  run: {tool_command('channel')} setup")


def new_request(c: dict, lane: str, name: str, title: str, sender: str | None = None,
                priority: str = "normal", after: str | None = None, force: bool = False,
                sections: dict[int, str] | None = None) -> pathlib.Path:
    """Write a request into the lane's inbox and log it. Raises ValueError with a readable reason.

    sections: optional bodies for the skeleton's `##` sections, by position (0 = goal, 1 = read first, …).
    """
    n = N(c)
    require_channel(c)
    lanes = {a["lane"]: a for a in c["agent"]}
    if lane not in lanes:
        raise ValueError(f"Unknown lane: {lane} (lanes: {', '.join(lanes)})")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise ValueError("name may only contain lowercase letters, digits and dashes")
    waiting = count(lane_dir(c, lane, "inbox"))
    cap = rules(c)["queue_limit"]
    if waiting >= cap and not force:
        raise ValueError(f"{lane} already has {waiting} waiting request(s) (limit {cap}). Use force to add anyway.")
    coord = c["coordinator"]["name"]
    sender = slug(sender or coord)
    base = f"{dt.datetime.now():%Y%m%d-%H%M}-{sender}-{name}"
    rid, i = base, 2
    while id_exists(channel_dir(c), rid):
        rid, i = f"{base}-{i}", i + 1
    agent = lanes[lane]["name"]
    text = n["request"].format(id=rid, title=title, sender=sender, agent=agent,
                               cc=n["cc"].format(coordinator=coord) if sender != slug(coord) else "",
                               priority=n["priority"][priority], after=after or n["no_prereq"])
    if sections:
        head, *parts = re.split(r"(?m)^(?=## )", text)
        for i, body in sections.items():
            if body and i < len(parts):
                heading = parts[i].splitlines()[0]
                parts[i] = f"{heading}\n{body.strip()}\n\n"
        text = head + "".join(parts)
    target = lane_dir(c, lane, "inbox") / f"{rid}.md"
    target.write_text(text, encoding="utf-8")
    append_log(c, f"{sender} · {rid} · " + n["log_request"].format(agent=agent, title=title))
    return target


def cmd_request(c: dict, args) -> int:
    try:
        target = new_request(c, args.lane, args.name, args.title, args.sender, args.priority, args.after, args.force)
    except ValueError as e:
        print(e)
        return 1
    print(target)
    return 0


def cmd_watch(c: dict, args) -> int:
    n = N(c)
    lanes = args.lane or [a["lane"] for a in c["agent"]]
    limit = rules(c)["heartbeat_minutes"]
    deadline = time.time() + args.hours * 3600
    pattern = f"*{n['result_suffix']}"
    before = {str(p) for l in lanes for p in lane_dir(c, l, "results").glob(pattern)}
    while time.time() < deadline:
        for l in lanes:
            for p in sorted(lane_dir(c, l, "results").glob(pattern)):
                new = (id_matches(channel_dir(c), result_id(c, p), args.id) if args.id else str(p) not in before)
                if new:
                    time.sleep(5)  # let the agent finish writing
                    print(f"RESULT [{l}] {p}")
                    print("\n".join(read(p).splitlines()[:30]))
                    return 0
            hb = lane_dir(c, l) / n["heartbeat"]
            waiting = count(lane_dir(c, l, "inbox")) + count(lane_dir(c, l, "working"))
            if hb.exists() and waiting and (time.time() - hb.stat().st_mtime) / 60 > limit \
                    and not is_quiet(read(hb)):
                print(f"NO HEARTBEAT [{l}]: last {dt.datetime.fromtimestamp(hb.stat().st_mtime):%Y-%m-%d %H:%M}; "
                      f"{waiting} request(s) waiting")
                return 2
        time.sleep(args.interval)
    print(f"TIMEOUT: no result within {args.hours} h")
    return 1


def cmd_lock(c: dict, args) -> int:
    lk_cfg = rules(c)["lock"]
    lk = channel_dir(c) / N(c)["lock"]
    pat = re.compile(lk_cfg["process_pattern"]) if lk_cfg.get("process_pattern") else None
    running = sorted({p for p in processes() if pat.search(p)}) if pat else []
    if args.action == "status":
        print(f"Lock: {read(lk).strip() if lk.exists() else 'free'}")
        print(f"Matching processes: {', '.join(running) or 'none'}")
        return 0
    if not args.agent:
        print("--agent is required")
        return 1
    if args.action == "acquire":
        if lk.exists():
            print(f"BUSY: lock held by {read(lk).strip()}")
            return 1
        if running:
            print(f"BUSY: running process: {', '.join(running)}")
            return 1
        try:
            with open(lk, "x", encoding="utf-8") as f:  # create only if absent: race-safe
                f.write(f"{args.agent} · {now()} · {args.id or '-'}\n")
        except FileExistsError:
            print("BUSY: someone took the lock a moment ago")
            return 1
        print("ACQUIRED")
        return 0
    if args.action == "release":
        if not lk.exists():
            print("Lock is already free")
            return 0
        owner = read(lk).split("·")[0].strip()
        if owner != args.agent and not args.force:
            print(f"Lock belongs to {owner}; not released. (Coordinator, after confirming no process runs: --force)")
            return 1
        lk.unlink()
        if owner != args.agent:
            append_log(c, f"{args.agent} · " + N(c)["log_stale_lock"].format(owner=owner))
        print("RELEASED")
        return 0
    return 1


def actor(c: dict, args) -> str:
    """Whose name goes in the log: the coordinator's, unless the caller says otherwise (the control panel: the user)."""
    return getattr(args, "by", None) or c["coordinator"]["name"]


def cmd_stop(c: dict, args) -> int:
    """Kill switch: every agent finishes nothing new, takes nothing new, and says so in its heartbeat."""
    sw = channel_dir(c) / N(c)["stop"]
    reason = args.reason or N(c)["stop_default"]
    sw.write_text(f"{now()} · {reason}\n", encoding="utf-8")
    append_log(c, f"{actor(c, args)} · " + N(c)["log_stop"].format(reason=reason))
    print(f"STOP on: {sw}\nAgents stop at their next loop step. Undo: channel.py resume")
    return 0


def cmd_resume(c: dict, args) -> int:
    sw = channel_dir(c) / N(c)["stop"]
    if not sw.exists():
        print("STOP is already off")
        return 0
    sw.unlink()
    append_log(c, f"{actor(c, args)} · " + N(c)["log_resume"])
    print("STOP off. Agents resume on their next loop step (a closed session needs its kickoff text again).")
    return 0


def cmd_reclaim(c: dict, args) -> int:
    """Move a stalled lane's waiting work to coordinator/taken/ so the coordinator can do it itself."""
    n = N(c)
    if args.lane not in {a["lane"] for a in c["agent"]}:
        print(f"Unknown lane: {args.lane}")
        return 1
    hb = lane_dir(c, args.lane) / n["heartbeat"]
    mins = (time.time() - hb.stat().st_mtime) / 60 if hb.exists() else 1e9
    if mins < rules(c)["heartbeat_minutes"] and not args.force:
        print(f"{args.lane} had a heartbeat {int(mins)} min ago: it is not stalled. "
              f"Log a deadline first; use --force after it passes.")
        return 1
    dest = channel_dir(c) / n["coordinator"] / n["taken"]
    dest.mkdir(parents=True, exist_ok=True)
    moved = []
    wanted = [f for sub in ("working", "inbox") for f in sorted(lane_dir(c, args.lane, sub).glob("*.md"))
              if not args.id or id_matches(channel_dir(c), f.stem, args.id)]
    for f in wanted:
        f.replace(dest / f.name)
        moved.append(f.stem)
    if not moved:
        print("Nothing to reclaim")
        return 0
    append_log(c, f"{actor(c, args)} · " + n["log_reclaim"].format(lane=args.lane, ids=", ".join(moved)))
    print(f"Moved to {dest}:\n  " + "\n  ".join(moved) +
          "\nIf the lane held the lock, check its process is gone before `lock release --force`."
          "\nWrite the result into the lane's results/ yourself, crediting both (e.g. 'code: lane, verification: coordinator').")
    return 0


def cmd_doctor(c: dict, args) -> int:
    """Checks that catch the usual setup mistakes. Exit 1 if any problem is found."""
    ok, bad, warn = "  ok    ", "  FAIL  ", "  warn  "
    problems = 0
    p = c["project"]
    print(f"Config: {c['_file']}")
    print((ok if sys.version_info >= (3, 11) else bad) + f"Python {sys.version.split()[0]} (3.11+ needed)")
    repo, ch = expand(p["repo"]), channel_dir(c)
    print((ok if repo.exists() else bad) + f"repo exists: {repo}")
    problems += not repo.exists()
    print((ok if ch.exists() else warn) + f"channel exists: {ch}" + ("" if ch.exists() else "  → channel.py setup"))
    try:
        inside = ch.resolve().is_relative_to(repo.resolve())
    except OSError:
        inside = False
    if inside:
        print(warn + "the channel is inside the repo: agents' git commands will see it (keep it outside)")
    wt = c["coordinator"].get("worktree")
    if wt:
        print((ok if expand(wt).exists() else warn) + f"coordinator worktree: {expand(wt)}"
              + ("" if expand(wt).exists() else f"  → git -C {repo} worktree add {expand(wt)}"))
    if os.environ.get("ANTHROPIC_API_KEY"):
        print(bad + "ANTHROPIC_API_KEY is set in this environment: Claude Code may bill the API instead of "
                    "your subscription. Remove it; script workers read CHANNEL_WORKER_KEY.")
        problems += 1
    else:
        print(ok + "ANTHROPIC_API_KEY not set")
    if any(a["type"] == "script" for a in c["agent"]):
        has = bool(os.environ.get("CHANNEL_WORKER_KEY"))
        print((ok if has else warn) + "CHANNEL_WORKER_KEY " + ("set" if has else "not set (needed by the script worker)"))
    for f in rules(c)["protected_files"]:
        q = (repo / f) if not pathlib.Path(f).is_absolute() else pathlib.Path(f)
        print((ok if q.exists() else warn) + f"protected file: {q}")
    hooks, _ = hooks_dir(repo)
    guarded = bool(hooks) and "guard.py" in read(hooks / "pre-commit")
    print((ok if guarded else warn) + "guard pre-commit hook " +
          ("installed" if guarded else f"not installed  → {tool_command('guard')} install"))
    if (ch / N(c)["stop"]).exists():
        print(warn + f"STOP switch is on: {read(ch / N(c)['stop']).strip()}")
    print("\n" + ("No problems found." if not problems else f"{problems} problem(s) found."))
    return 1 if problems else 0


# ─────────────────────────────── init ────────────────────────────────

LAYOUTS = {
    "starter": "coordinator + implementer + researcher + script worker",
    "two-agents": "coordinator + one implementer (the smallest setup)",
    "five-agents": "coordinator + four lanes, shared quota, an engine lock",
}


def layout_file(layout: str, language: str) -> pathlib.Path:
    if layout == "starter":
        return EXAMPLES / "turkish.toml" if language == "tr" else STARTER
    return EXAMPLES / f"{layout}.toml"


def toml_str(value: str) -> str:
    import json
    return json.dumps(value, ensure_ascii=False)


def set_key(text: str, section: str | None, key: str, value: str) -> str:
    """Replace the first `key = …` line of a section ([project]) or of the top level (section None)."""
    lines = text.splitlines(keepends=True)
    current = None
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("["):
            current = stripped.strip("[]").strip()
            continue
        if current == section and re.match(rf"{re.escape(key)}\s*=", stripped):
            comment = ""
            m = re.search(r"\s+#.*$", line.rstrip("\n"))
            if m and not line.strip().startswith("#"):
                comment = "   " + m.group(0).strip()
            lines[i] = f"{key} = {value}{comment}\n"
            return "".join(lines)
    if section is None:
        return f"{key} = {value}\n" + text
    return text


def ask(question: str, default: str) -> str:
    try:
        answer = input(f"{question} [{default}]: ").strip()
    except EOFError:
        answer = ""
    return answer or default


def cmd_init(args) -> int:
    target = pathlib.Path(args.path).resolve()
    if target.exists():
        print(f"{target} already exists; nothing changed. Edit it, or pass --path for a new file.")
        return 1
    here = pathlib.Path.cwd()
    interactive = sys.stdin.isatty() and not args.yes
    language = args.language or "en"
    layout = args.layout or "starter"
    name = args.name or here.name
    repo = args.repo or here.as_posix()
    if interactive:
        print("Agent topography · a new topography.toml (Enter keeps the value in brackets)\n")
        language = ask("Language of the generated channel (en / tr)", language)
        print("Layouts: " + "; ".join(f"{k}: {v}" for k, v in LAYOUTS.items()))
        layout = ask("Layout", layout)
        name = ask("Project name", name)
        repo = ask("Repository folder the agents work in", repo)
    if language not in LANGUAGES or layout not in LAYOUTS:
        print(f"language must be one of {', '.join(LANGUAGES)}; layout one of {', '.join(LAYOUTS)}")
        return 1
    channel = args.channel or (pathlib.Path(repo).expanduser().parent / f"{pathlib.Path(repo).name}-channel").as_posix()
    if interactive:
        channel = ask("Channel folder (keep it outside the repository)", channel)
    test = args.test_command or ""
    if interactive:
        test = ask("Command that runs your tests (empty if none)", test)

    text = layout_file(layout, language).read_text(encoding="utf-8")
    text = set_key(text, None, "language", toml_str(language))
    text = set_key(text, "project", "name", toml_str(name))
    text = set_key(text, "project", "repo", toml_str(repo))
    text = set_key(text, "project", "channel", toml_str(channel))
    text = set_key(text, "coordinator", "worktree", toml_str(""))
    text = set_key(text, "rules", "test_command", toml_str(test))
    target.write_text(text, encoding="utf-8")
    cmd = tool_command("channel")
    print(f"\nWrote {target}\n"
          f"\nNext:\n"
          f"  1. Open it and describe your agents: names, tools, quota pools, tasks, red lines.\n"
          f"  2. {cmd} setup --dry-run     (shows what it will create)\n"
          f"  3. {cmd} setup\n"
          f"  4. {cmd} doctor\n"
          f"  5. {tool_command('guard')} install   (machine-enforced rules for every agent's commits)")
    return 0


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="channel.py", description=__doc__.split("\n\n")[0])
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", type=pathlib.Path, default=DEFAULT_CONFIG, help="config file (topography.toml)")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="write a new topography.toml in this folder (asks a few questions)")
    p.add_argument("--path", default="topography.toml", help="where to write it (default: ./topography.toml)")
    p.add_argument("--layout", choices=list(LAYOUTS), help="which example to start from (default: starter)")
    p.add_argument("--language", choices=list(LANGUAGES))
    p.add_argument("--name", help="project name (default: this folder's name)")
    p.add_argument("--repo", help="repository folder (default: this folder)")
    p.add_argument("--channel", help="channel folder (default: <repo>-channel next to the repository)")
    p.add_argument("--test-command", help="command that runs your tests")
    p.add_argument("--yes", action="store_true", help="ask nothing; use the flags and defaults")
    p = sub.add_parser("setup", parents=[common], help="set up the channel from the config")
    p.add_argument("--refresh", action="store_true", help="regenerate generated files from the config")
    p.add_argument("--dry-run", action="store_true", help="show what would be done, write nothing")
    sub.add_parser("status", parents=[common], help="lane queues, heartbeats, lock")
    p = sub.add_parser("request", parents=[common], help="open a new request")
    p.add_argument("--lane", required=True)
    p.add_argument("--name", required=True, help="short name (end of the request ID)")
    p.add_argument("--title", required=True)
    p.add_argument("--sender", help="default: the coordinator")
    p.add_argument("--priority", default="normal", choices=["normal", "urgent"])
    p.add_argument("--after", help="prerequisite request ID")
    p.add_argument("--force", action="store_true", help="ignore the queue limit")
    p = sub.add_parser("watch", parents=[common], help="wait for a new result or a stalled agent")
    p.add_argument("--id", nargs="*", default=[])
    p.add_argument("--lane", nargs="*")
    p.add_argument("--hours", type=float, default=12)
    p.add_argument("--interval", type=int, default=30, help=argparse.SUPPRESS)
    p = sub.add_parser("stop", parents=[common], help="kill switch: all agents stop at their next step")
    p.add_argument("--reason")
    sub.add_parser("resume", parents=[common], help="turn the kill switch off")
    p = sub.add_parser("reclaim", parents=[common], help="take a stalled lane's waiting work")
    p.add_argument("--lane", required=True)
    p.add_argument("--id", nargs="*", default=[])
    p.add_argument("--force", action="store_true", help="even if the heartbeat is recent")
    sub.add_parser("doctor", parents=[common], help="check the setup for common mistakes")
    p = sub.add_parser("lock", parents=[common], help="shared resource lock")
    p.add_argument("action", choices=["status", "acquire", "release"])
    p.add_argument("--agent")
    p.add_argument("--id")
    p.add_argument("--force", action="store_true")

    args = ap.parse_args()
    if args.command == "init":
        return cmd_init(args)
    try:
        c = load_config(args.config)
    except ConfigError as e:
        print(e, file=sys.stderr)
        return 3
    if args.command not in ("setup", "status", "doctor"):
        try:
            require_channel(c)
        except ValueError as e:
            print(e, file=sys.stderr)
            return 1
    return {"setup": cmd_setup, "status": cmd_status, "request": cmd_request,
            "watch": cmd_watch, "lock": cmd_lock, "stop": cmd_stop, "resume": cmd_resume,
            "reclaim": cmd_reclaim, "doctor": cmd_doctor}[args.command](c, args)


if __name__ == "__main__":
    sys.exit(main())
