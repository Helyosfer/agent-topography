# Agent Topography

**A file-based operating model for teams of AI coding agents.** One coordinator, one lane per agent, one config file. Claude Code, Codex, a browser agent and an API script work in the same system, from different vendors, without knowing about each other.

[Türkçe](README.tr.md) · **[Set up your own](docs/CUSTOMIZE.md)** · [The topography](docs/TOPOGRAPHY.md) · [Channel protocol](docs/PROTOCOL.md) · [Field notes](docs/FIELD-NOTES.md) · [Tools](tools)

---

Running a large project alone with one model hits two walls: **the context gets polluted**, and **the most expensive model's quota melts away on light work.** This repo solves that with **division of labor** instead of "a better model", and makes it copyable: describe your agents in [`topography.toml`](topography.toml), run one command, and paste a kickoff text into each agent.

It grew out of months of real sessions on an Unreal Engine 5 / C++ game, then was checked against several other projects (web apps, bots, a video pipeline). Every rule in it exists because something went wrong without it: see the [field notes](docs/FIELD-NOTES.md).

![A real session: setting up a channel, opening a request, the watcher picking up Codex's result, and guard.py refusing git add -A](docs/assets/demo.svg)

<sub>A real run of the tools against a throwaway channel; only the agent's own work is simulated. Regenerate it with <code>python docs/assets/make-demo.py</code>.</sub>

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

Python 3.11+ only, no packages to install. Windows, macOS and Linux.

```bash
git clone https://github.com/Helyosfer/agent-topography
cd agent-topography
# edit topography.toml: your project, your agents, your quota pools and red lines
python tools/channel.py setup --dry-run   # see what it will create
python tools/channel.py setup
python tools/channel.py doctor            # catches the usual setup mistakes
python tools/guard.py install             # machine-enforced rules for every agent's commits
```

`setup` creates the channel folder and, for every agent, standing instructions with rules **by lane type** plus a one-time kickoff text (`START.md`). Paste the coordinator's kickoff into your lead agent and each lane's into its agent. The loop then runs on its own.

Set `language = "tr"` for a fully Turkish channel (instructions, folder names, log). Other languages: copy `templates/en/` (see [Customize → Language](docs/CUSTOMIZE.md#language)).

| Ready-made config | What |
|---|---|
| [`topography.toml`](topography.toml) | Starter: coordinator + implementer + researcher + script worker |
| [`examples/two-agents.toml`](examples/two-agents.toml) | Smallest: Claude + Codex on a web app |
| [`examples/five-agents.toml`](examples/five-agents.toml) | The setup this repo describes: five agents, four quota pools, an engine lock |
| [`examples/turkish.toml`](examples/turkish.toml) | A Turkish channel |

## Four ideas

1. **Agents talk through files, not APIs.** One channel folder; one identical lane per agent (`inbox/ → working/ → results/ → archive/`), a heartbeat file and one shared append-only log. Any tool that can read and write files can join.
2. **"DONE" is not enough.** Every agent checks its own work first (each acceptance criterion ✔/✘ with evidence, plus what it did *not* verify). The coordinator then inspects the evidence itself and writes `ACCEPT` or `FIX`. A correct `STOPPED` is a success.
3. **Trust comes from gates, not approvals.** Agents don't wait for you, because what they may not do is written down (payments, logins, messages, irreversible steps), collisions are governed by rules (lock, worktrees, queue limit, explicit-path commits) and quota is managed (90% rule, `limit` heartbeats, API budget caps).
4. **The rules that matter most are kept by a machine.** [`guard.py`](tools/guard.py) refuses `git add -A`, force-pushes, `--no-verify`, setting `ANTHROPIC_API_KEY` and changes to protected files, as a Claude Code hook and as a git pre-commit hook any agent hits.

## Day to day

| Command | Does |
|---|---|
| `channel.py status` | Queues, heartbeats, the lock, the STOP switch |
| `channel.py request --lane codex --name fix-login --title "…"` | Opens a request with a correct ID, respecting the queue limit |
| `channel.py watch` | The coordinator's watcher: wakes on a new result or a stalled agent |
| `channel.py lock acquire / release / status` | Race-safe lock for one shared heavy resource (engine, GPU, emulator) |
| `channel.py stop` · `resume` | Kill switch: every agent stops at its next loop step |
| `channel.py reclaim --lane codex` | Takes a stalled lane's waiting work to the coordinator |
| `channel.py setup --refresh` | Regenerates instructions after a config change; never touches the log, requests or your hand edits |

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
| [`tools/channel.py`](tools/channel.py) | Setup and daily commands |
| [`tools/guard.py`](tools/guard.py) | Hooks that enforce the hard rules |
| [`tools/api-worker.py`](tools/api-worker.py) | The script lane: a budget-capped Claude API worker (`pip install anthropic`) |
| [`tools/set-key.ps1`](tools/set-key.ps1), [`tools/start-worker.ps1`](tools/start-worker.ps1) | Hidden key entry and a singleton launcher (Windows) |
| [`templates/en/`](templates/en), [`templates/tr/`](templates/tr) | Everything `setup` generates; edit to change the wording |
| [`docs/`](docs) | [Topography](docs/TOPOGRAPHY.md) · [Protocol](docs/PROTOCOL.md) · [Customize](docs/CUSTOMIZE.md) · [Field notes](docs/FIELD-NOTES.md) · [Setup by an AI agent](docs/AI-SETUP.md) · [Turkish](docs/tr) |
| [`manifest/`](manifest) | The MCP servers, plugins and skills this setup uses |

Model and subscription names are examples; the protocol does not depend on any vendor. This repo contains **no secrets**: no tokens, keys, passwords, server addresses or personal data.

Before running consumer subscriptions unattended around the clock, check their terms of service; a spend-capped API key is the robust option for headless runners.

## License

[MIT](LICENSE)
