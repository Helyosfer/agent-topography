# Agent Topography

**A file-based operating model for teams of AI coding agents.** One coordinator, one lane per agent, one config file. Claude Code, Codex, a browser agent and an API script work in the same system, from different vendors, without knowing about each other.

[Türkçe](README.tr.md) · **[Set up your own](docs/CUSTOMIZE.md)** · [The topography](docs/TOPOGRAPHY.md) · [Channel protocol](docs/PROTOCOL.md) · [Field notes](docs/FIELD-NOTES.md) · [Tools](tools)

---

Running a large project alone with one model hits two walls: **the context gets polluted**, and **the most expensive model's quota melts away on light work.** This repo solves that with **division of labor** instead of "a better model", and makes it copyable: describe your agents in [`topography.toml`](topography.toml), run one command, and paste a kickoff text into each agent.

It grew out of months of real sessions on an Unreal Engine 5 / C++ game, then was checked against several other projects (web apps, bots, a video pipeline). Every rule in it exists because something went wrong without it: see the [field notes](docs/FIELD-NOTES.md).

![A real session: setting up a channel, opening a request, the watcher picking up Codex's result, guard.py refusing git add -A, then the same loop as MCP tool calls](docs/assets/demo.svg)

<sub>A real run of the tools against a throwaway channel. In the first half only the agent's own work is simulated; the MCP half is real tool calls to <code>topo mcp</code> with fields of the real responses. Regenerate it with <code>python docs/assets/make-demo.py</code>.</sub>

```mermaid
flowchart LR
    U(["👤 You"]) -- goals · red lines --> C["🧠 Coordinator<br/>splits · reviews · commits"]
    C -- "inbox/" --> K[("📁 channel/")]
    K --> CX["⚙️ Implementer<br/>code · tests"] & LU["📝 Read-only<br/>drafts · audits"] & H["🔎 Research<br/>browser · sources"] & HK["⚡ Script worker<br/>API · budget cap"]
    CX & LU & H & HK -- "results/ + self-check" --> K
    K -- RESULT --> C
    C -- "ACCEPT / FIX" --> K
```

## Quick start

**Fastest: let your AI agent do it.** In your project folder, paste this into Claude Code, Codex or any coding agent:

```text
Set up agent-topography in this project: follow https://raw.githubusercontent.com/Helyosfer/agent-topography/main/INSTALL.md
```

It installs `topo`, works out what it can from the project (test command, language, itself as coordinator), asks you once which other agents you use, writes the config and the channel, installs the guard hook and connects the channel to itself as MCP tools. [`INSTALL.md`](INSTALL.md) is exactly what it follows.

**By hand:** Python 3.11+, no other dependencies. Windows, macOS and Linux.

**Install once** (either works; both put a `topo` command on your PATH):

```bash
pipx install git+https://github.com/Helyosfer/agent-topography
uv tool install git+https://github.com/Helyosfer/agent-topography
```

**Then, in your project folder:**

```bash
topo init                  # asks a few questions, writes topography.toml
topo setup --dry-run       # shows what it will create
topo setup                 # the channel, every agent's instructions, the kickoff texts
topo doctor                # catches the usual setup mistakes
topo guard install         # machine-enforced rules for every agent's commits
```

Try it without installing anything: `uvx --from git+https://github.com/Helyosfer/agent-topography topo init` (for daily use install it: the hooks and generated instructions point at the installed copy). Prefer a clone? `git clone` the repo and run the same commands as `python tools/channel.py …` and `python tools/guard.py …`.

`setup` creates the channel folder and, for every agent, standing instructions with rules **by lane type** plus a one-time kickoff text (`START.md`). Paste the coordinator's kickoff into your lead agent and each lane's into its agent. The loop then runs on its own.

Set `language = "tr"` for a fully Turkish channel (instructions, folder names, log). Other languages: copy `templates/en/` (see [Customize → Language](docs/CUSTOMIZE.md#language)).

**Or as MCP tools.** `topo mcp` serves the channel as an MCP server, so Claude Code, Codex, Cursor, Gemini CLI or any MCP client opens requests, waits for results, reviews them and takes work with tool calls instead of shell commands ([details](docs/CUSTOMIZE.md#mcp-server)):

```bash
pipx install --force "agent-topography[mcp] @ git+https://github.com/Helyosfer/agent-topography"
claude mcp add topography -- topo mcp --config /path/to/topography.toml
codex mcp add topography -- topo mcp --config /path/to/topography.toml
```

**Any agent can lead.** The coordinator is whatever you put in `[coordinator]`: Claude Code with Codex as a helper, or the other way round ([`examples/codex-leads.toml`](examples/codex-leads.toml)), or Gemini, Cursor, anything that reads and writes files.

| Ready-made config | What |
|---|---|
| [`topography.toml`](topography.toml) | Starter: coordinator + implementer + researcher + script worker (`topo init`) |
| [`examples/two-agents.toml`](examples/two-agents.toml) | Smallest: Claude + Codex on a web app (`topo init --layout two-agents`) |
| [`examples/five-agents.toml`](examples/five-agents.toml) | The setup this repo describes: five agents, four quota pools, an engine lock |
| [`examples/codex-leads.toml`](examples/codex-leads.toml) | Roles reversed: Codex coordinates, Claude Code is a lane |
| [`examples/turkish.toml`](examples/turkish.toml) | A Turkish channel (`topo init --language tr`) |

## Four ideas

1. **Agents talk through files, not APIs.** One channel folder; one identical lane per agent (`inbox/ → working/ → results/ → archive/`), a heartbeat file and one shared append-only log. Any tool that can read and write files can join.
2. **"DONE" is not enough.** Every agent checks its own work first (each acceptance criterion ✔/✘ with evidence, plus what it did *not* verify). The coordinator then inspects the evidence itself and writes `ACCEPT` or `FIX`. A correct `STOPPED` is a success.
3. **Trust comes from gates, not approvals.** Agents don't wait for you, because what they may not do is written down (payments, logins, messages, irreversible steps), collisions are governed by rules (lock, worktrees, queue limit, explicit-path commits) and quota is managed (90% rule, `limit` heartbeats, API budget caps).
4. **The rules that matter most are kept by a machine.** [`guard.py`](tools/guard.py) refuses `git add -A`, `git commit -a`, force-pushes, `--no-verify`, setting `ANTHROPIC_API_KEY` and changes to protected files or folders, as a Claude Code hook and as a git pre-commit hook any agent hits.

## Day to day

| Command | Does |
|---|---|
| `channel.py status` | Queues, heartbeats, the lock, the STOP switch |
| `channel.py request --lane codex --name fix-login --title "…"` | Opens a request with a correct ID, respecting the queue limit |
| `channel.py watch` | The coordinator's watcher: wakes on a new result or a stalled agent |
| `channel.py lock acquire / release / status` | Race-safe lock for one shared heavy resource (engine, GPU, emulator) |
| `channel.py stop` · `resume` | Kill switch: every agent stops at its next loop step |
| `topo ui` | The [control panel](docs/CUSTOMIZE.md#control-panel) in your browser. Simple: talk to Codex, Claude or Antigravity and choose the thinking effort per message. Advanced: what waits for you, every lane, review and stop buttons |
| `channel.py reclaim --lane codex` | Takes a stalled lane's waiting work to the coordinator |
| `channel.py setup --refresh` | Regenerates instructions after a config change; never touches the log, requests or your hand edits |

![The simple panel: a conversation with Codex, with the thinking effort chosen per message](docs/assets/chat.png)

![The advanced panel: what waits for you on top, then each lane as a path its requests move along](docs/assets/ui.png)

## The setup it came from

| Agent | Quota pool | Role |
|---|---|---|
| **Claude Opus 5.5** (Claude Code) + Opus/Sonnet sub-agents | Claude Max | Splits work, writes requests, reviews every result, architecture, commits |
| **Codex** (GPT-6.2 Sol) | ChatGPT Plus | Implementation with written acceptance criteria, tests, bot runs |
| **Luna** | ChatGPT Plus (shared) | Read-only: translation sweeps, document freshness, copy review |
| **Hydrogen** (Antigravity) | Google AI Pro | Browser: papers, licenses, prices, free assets |
| **Haiku 5.5** (Claude API) | Prepaid credit, capped | A script polling its queue: summaries, consistency checks, first-pass review |
| **You** | — | Start the loop once; logins, payments, final calls |

12 days in the field: **91** work packages, **357** log lines, **135** ACCEPT decisions, automated tests **75 → 109**, none loosened. Details: [The topography](docs/TOPOGRAPHY.md).

## What's in the repo

| Path | What |
|---|---|
| [`topography.toml`](topography.toml), [`examples/`](examples) | Configs |
| [`tools/channel.py`](tools/channel.py) | Setup and daily commands (`topo …` when installed) |
| [`tools/guard.py`](tools/guard.py) | Hooks that enforce the hard rules |
| [`tools/ui_server.py`](tools/ui_server.py), [`tools/agents.py`](tools/agents.py), [`tools/ui/`](tools/ui) | The control panel (`topo ui`) |
| [`tools/mcp_server.py`](tools/mcp_server.py) | The channel as MCP tools (`topo mcp`) |
| [`tools/api-worker.py`](tools/api-worker.py) | The script lane: a budget-capped Claude API worker (`pip install anthropic`) |
| [`tools/set-key.ps1`](tools/set-key.ps1), [`tools/start-worker.ps1`](tools/start-worker.ps1) | Hidden key entry and a singleton launcher (Windows) |
| [`templates/en/`](templates/en), [`templates/tr/`](templates/tr) | Everything `setup` generates; edit to change the wording |
| [`pyproject.toml`](pyproject.toml), [`agent_topography/`](agent_topography) | The installable package: the `topo` command wraps the tools above |
| [`tests/`](tests) | `python -m pytest` (needs `pip install pytest mcp`); CI runs it on Linux, Windows and macOS |
| [`docs/`](docs) | [Topography](docs/TOPOGRAPHY.md) · [Protocol](docs/PROTOCOL.md) · [Customize](docs/CUSTOMIZE.md) · [Field notes](docs/FIELD-NOTES.md) · [Setup by an AI agent](docs/AI-SETUP.md) · [Turkish](docs/tr) |
| [`manifest/`](manifest) | The MCP servers, plugins and skills this setup uses |
| [`CHANGELOG.md`](CHANGELOG.md) | What changed in each version |

Model and subscription names are examples; the protocol does not depend on any vendor. This repo contains **no secrets**: no tokens, keys, passwords, server addresses or personal data.

Before running consumer subscriptions unattended around the clock, check their terms of service; a spend-capped API key is the robust option for headless runners.

## License

[MIT](LICENSE)
