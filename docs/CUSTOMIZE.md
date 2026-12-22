# Set up your own

This repo describes one person's setup ([`TOPOGRAPHY.md`](TOPOGRAPHY.md)). This page is about setting up **yours**: your own project, whichever agents your subscriptions give you, your own rules.

The only file you edit is [`topography.toml`](../topography.toml). [`tools/channel.py`](../tools/channel.py) generates the rest: the channel folder, the role table, every agent's instructions and the kickoff text you paste into each agent.

Prefer to have an AI agent do this with you? Give it [`AI-SETUP.md`](AI-SETUP.md).

---

## Install

```bash
pipx install git+https://github.com/Helyosfer/agent-topography          # or: uv tool install git+…
pipx install "agent-topography[worker] @ git+https://github.com/Helyosfer/agent-topography"   # + the API worker
pipx install "agent-topography[mcp] @ git+https://github.com/Helyosfer/agent-topography"      # + the MCP server
```

This puts `topo` on your PATH. Every command in this guide has two spellings:

| Installed | From a clone |
|---|---|
| `topo init`, `topo setup`, `topo status` … | `python tools/channel.py init`, `… setup`, `… status` … |
| `topo guard install` … | `python tools/guard.py install` … |
| `topo worker --config …` | `python tools/api-worker.py --config …` |
| `topo mcp --config …` | `python tools/mcp_server.py --config …` |

`topo` reads `./topography.toml` by default, so run it from your project folder (or pass `--config`). The instructions it generates tell agents to run `topo …` too; if `topo` is not on the PATH (for example under `uvx`), they get the full `python -m agent_topography` command instead (under `uvx`, the `uvx --from …` command). `uvx` is for trying it out: the git hooks `topo guard install` writes point at the interpreter that ran it, so install the tool before you use it day to day. Update with `pipx upgrade agent-topography` (or `uv tool upgrade agent-topography`), then `topo setup --refresh`.

**`topo init`** writes a new `topography.toml` in the current folder from one of the examples and asks for the language, the layout (`starter`, `two-agents`, `five-agents`), the project name, the repository and channel folders and the test command. `--yes` asks nothing and uses the flags (`--language`, `--layout`, `--name`, `--repo`, `--channel`, `--test-command`). It never overwrites an existing file.

## Setup in 10 minutes

**You need:** Python 3.11+ (no extra packages) and git. Works on Windows, macOS and Linux.

**1. Get the repo.** If you want to keep your own changes, *fork* it on GitHub first, then:

```bash
git clone https://github.com/<your-name>/agent-topography
cd agent-topography
```

**2. Edit `topography.toml`.** At least:

- `[project]` → `name`, `description`, `repo` (the folder your code is in), `channel` (an empty folder for the channel; keep it **outside** the repo)
- `[coordinator]` → the agent that splits and reviews the work (Claude Code for most people)
- `[[agent]]` blocks → one block per helper agent you have. Delete the ones you don't have; copy and paste to add one.
- `[rules]` → `test_command` and your project's own `red_lines`

To start from a ready-made example instead: [`examples/two-agents.toml`](../examples/two-agents.toml) (Claude + Codex, a web project), [`examples/five-agents.toml`](../examples/five-agents.toml) (the setup this repo describes) or [`examples/turkish.toml`](../examples/turkish.toml) (a Turkish channel). Pass it with `--config`.

**3. Dry run first, then set up:**

```bash
python tools/channel.py setup --dry-run    # shows what it would do, writes nothing
python tools/channel.py setup
```

If any `<…>` placeholders are left unfilled in the config, it warns you at the end.

**4. Check the setup:**

```bash
python tools/channel.py doctor
python tools/guard.py install              # git hook that protects protected_files (see below)
```

**5. Start the agents.** Setup prints the paths at the end:

- Paste the text in `<channel>/coordinator/START.md` into the coordinator's session.
- Paste each lane's `<channel>/<lane>/START.md` into that agent, once.
- If you have a script worker: `python tools/api-worker.py --config topography.toml` (see [the API worker](#the-api-worker-optional) for the key).

**6. Watch:**

```bash
python tools/channel.py status
```

That's it. From then on the coordinator writes requests, the agents leave results, and you step in only for logins, payments and final calls.

---

## The config file

Config keys are English in every language. Only the value of `language` changes the generated text and the folder names (see [Language](#language)). Every path accepts `~` and environment variables; on Windows a Git Bash style `/c/Users/...` path works too.

`channel.py` validates the file before every command and stops with exit code 3 and a list of problems if something is wrong (a missing section, an empty required field, a bad lane name, an unknown type).

### Top level

| Key | Default | What |
|---|---|---|
| `language` | `"en"` | `"en"` or `"tr"`: the language of the generated text **and** of the folder and file names |

### `[project]`

| Key | What | Example |
|---|---|---|
| `name` | Required. The project's name; it opens every instruction file | `"My web app"` |
| `description` | One sentence; agents read their context from it every session | `"A small SaaS built with Next.js; solo developer"` |
| `repo` | Required. The folder your code is in | `"~/code/my-web-app"` |
| `channel` | Required. The channel folder; created if it doesn't exist. Keep it outside the repo (`doctor` warns otherwise) | `"~/code/my-web-app-channel"` |

### `[coordinator]`

| Key | What |
|---|---|
| `name` | Required. Appears in the role table, every instruction file and the log |
| `tool`, `model`, `quota` | Shown in the role table and the kickoff text |
| `subagents` | How the coordinator hands work to its own sub-agents (`""` if it has none) |
| `worktree` | The coordinator's own `git worktree`. Use it if a lane that writes works in the same repo; implementers are told never to write there, and `guard.py` protects files there too. `""` if none |

### `[rules]`

| Key | Default | What |
|---|---|---|
| `quota_threshold` | `90` | At this usage (%) an agent takes no new request |
| `queue_limit` | `2` | Most waiting requests per lane (`channel.py request` enforces it) |
| `heartbeat_minutes` | `30` | No heartbeat for this many minutes while work waits = "agent stalled" (`watch`, `status`, `reclaim`) |
| `context_threshold`, `context_limit` | `35`, `40` | The coordinator's context thresholds (%): no new work above the first, hand off at the second |
| `placeholder_email` | `"agent@example.org"` | For APIs that ask for an email; your personal address never goes out |
| `test_command` | `""` | The full test suite; implementers run it for every change, and the incoming coordinator session reruns it |
| `red_lines` | `[]` | Your project's own prohibitions; added to every instruction file |
| `protected_files` | `[]` | Files or whole folders no agent may change. Relative paths are taken from `repo` (and the coordinator's `worktree`); absolute paths work too. Checked by SHA256 in every task and refused by `guard.py` |

### `[rules.lock]`

If there is a heavy resource only one agent may use at a time (game engine, GPU, emulator, local database):

| Key | Default | What |
|---|---|---|
| `enabled` | `false` | If `true`, the lock rule is added to every instruction file |
| `resource` | `""` | A human-readable name |
| `process_pattern` | `""` | A regular expression matching the resource's process name; `channel.py lock acquire` refuses while such a process is running |

### `[[agent]]`

One block per lane.

| Key | Default | What |
|---|---|---|
| `name` | | The display name |
| `lane` | | Folder name: lowercase letters, digits and dashes (`codex`, `research`). Unique; `coordinator` and `sources` (and their Turkish forms `koordinator`, `kaynak`) are reserved |
| `type` | | `implementer`, `read-only`, `research` or `script` (see [Lane types](#lane-types)) |
| `tool`, `model`, `quota` | | For the role table. For a `script` lane, `model` is the API model ID the worker calls |
| `tasks` | `[]` | Which work goes to this lane; the coordinator routes by it |
| `poll_minutes` | `5` | How often the agent checks an empty queue |
| `extra_rules` | `[]` | Rules for this lane only |
| `budget_usd` | `20` | `script` only: the spending cap in dollars |
| `price_usd` | | `script` only: `[input, output]` in $ per 1M tokens, for a model `api-worker.py` has no price for |
| `stop_with` | | Another lane's name. This lane stops when that lane's heartbeat says `limit` or `stopped` and it has nothing whose prerequisite holds (a shared quota pool or work chain). The rule is generated into its instructions |

---

## Lane types

Every type adds **its own rules** to the common ones (the loop, the self-check, the 90% rule, the STOP switch, the safety rules). The full texts are under [`templates/en/instructions/`](../templates/en/instructions).

| Type | Writes to the repo? | Typical tool | What for | Extra rules |
|---|---|---|---|---|
| `implementer` | Yes, commits | Codex, a second Claude Code, Cursor | Code work with written acceptance criteria, tests | Only the files in the request; DO-NOT-TOUCH list; no `git add -A`; one request = one commit; a failing test first for bug fixes; never loosen a test; dry-run by default for scripts with side effects; tests never touch live services; reproduce CI's environment when CI fails; an exit checklist; never write to the coordinator's worktree |
| `read-only` | No | A cheaper model, a second chat | Translation sweeps, document checks, copy drafts | No change of any kind in the repo; output only under `drafts/`; freshness audits as a `file:line \| what it says \| the truth \| fix` table |
| `research` | No | An agent with a browser (Antigravity etc.) | Sources, licenses, prices, free assets | Verify every citation; quotes of at most 25 words; no pirate sources, no NC licenses; every downloaded file in the report; collect evidence, don't decide; never block the work (ESTIMATE meanwhile) |
| `script` | No | [`tools/api-worker.py`](../tools/api-worker.py) | Summaries, consistency checks, pre-review | Not a chat agent; a budget cap; reads attachments only from allowed roots |

**Which one should I pick?** If the agent writes and commits code: `implementer`. If it reads and produces text: `read-only`. If it uses a browser: `research`. If you have API credit and want a script for cheap, fast text jobs: `script`.

---

## Common scenarios

**I only have Claude Code and Codex.** Copy [`examples/two-agents.toml`](../examples/two-agents.toml). Claude coordinates; Codex is the only lane.

**I have one subscription.** Open the coordinator and the implementer as two separate sessions of the same tool. The quota pool is the same, so the gain from splitting is context isolation: the coordinator's context stays clean.

**The coordinator isn't Claude.** Change the names in `[coordinator]`; [`examples/codex-leads.toml`](../examples/codex-leads.toml) has Codex leading with Claude Code as a lane. The kickoff text doesn't depend on the tool; if it has no sub-agents, leave `subagents = ""`. The git pre-commit hook works for any tool; the `claude-hook` part of `guard.py` is for Claude Code only.

**Two lanes share one subscription.** Add `stop_with = "<the other lane>"` to the dependent one, as `luna` does in [`examples/five-agents.toml`](../examples/five-agents.toml).

**I'm on macOS / Linux.** `channel.py`, `guard.py` and `api-worker.py` run everywhere. The `.ps1` files are Windows conveniences only. Put the API key in your shell profile: `export CHANNEL_WORKER_KEY=…` (not in a file in the repo; somewhere only you read, like `~/.zshrc`).

**I want to add a lane.** Add an `[[agent]]` block to `topography.toml` and run `channel.py setup`. Existing lanes and the log are not affected.

**I changed a rule.** Run `channel.py setup --refresh`: the README, INSTRUCTIONS and START files are regenerated. Tell the agents "reread INSTRUCTIONS.md". `LOG.md`, `handoff.md`, heartbeats, requests and results are never rewritten.

**I edited an agent's instructions by hand and don't want `--refresh` to overwrite them.** Delete the `<!-- generated from topography.toml … -->` comment on the first line of the file. `--refresh` then keeps that file (it prints `kept`).

**I want my own rule texts.** Edit the Markdown files under `templates/<language>/`. The `{{field}}` placeholders are filled from the config.

---

## Language

`language = "en"` (the default) or `language = "tr"` picks the language of everything `setup` generates: the README, the instructions, the kickoff texts, the log lines, the request template, **and** the folder and file names. The config keys stay English in both.

| English (`en`) | Turkish (`tr`) |
|---|---|
| `inbox/` `working/` `results/` `archive/` | `istek/` `isleniyor/` `sonuc/` `arsiv/` |
| `drafts/` `sources/` | `taslak/` `kaynak/` |
| `LOG.md` · `LOCK.txt` · `STOP.txt` | `GUNLUK.md` · `KILIT.txt` · `DUR.txt` |
| `INSTRUCTIONS.md` · `START.md` · `heartbeat.txt` · `budget.json` | `TALIMAT.md` · `BASLAT.md` · `nabiz.txt` · `butce.json` |
| `coordinator/handoff.md` · `coordinator/taken/` | `koordinator/devir.md` · `koordinator/alinan/` |
| `<id>.RESULT.md` | `<kimlik>.SONUC.md` |

All tools read these names from one table in `channel.py`, so `status`, `watch`, `reclaim`, `guard.py` and `api-worker.py` work the same in both languages. The script worker reads attachments from `- Attach: <path>` lines and from the Turkish `- Ek: <path>` too.

Pick the language before the first `setup`. Switching it later creates a second set of folders next to the first; the old ones are not moved.

**Custom wording.** The texts live in `templates/<language>/` (`channel-README.md`, `handoff.md`, `instructions/*.md`, `start/*.md`). Edit them freely; keep the `{{field}}` placeholders, and in `instructions/<type>.md` keep the `role:`, `loop:` and `rules:` lines, which `channel.py` splits the file on.

**Adding a third language** (say `xx`):

1. Copy `templates/en/` to `templates/xx/` and translate it, keeping the placeholders and the `role:` / `loop:` / `rules:` lines.
2. In `tools/channel.py`, add an `"xx"` entry to `NAMES` (same keys as `"en"`: folder names, file names, the marker line, log phrases, the request template) and add `"xx"` to `LANGUAGES`. If your heartbeats use translated words for `limit`, `not started` or `stopped`, add them to `QUIET_HEARTBEAT` so the watcher doesn't count them as stalls.
3. In `tools/api-worker.py`, add `"xx"` entries to `TEXT` and `SYSTEM`.

A few generated lines are built in code rather than templates (the lock rule, the protected-files line, the `stop_with` rule, the role table and folder tree captions); for a new language they come out in English until you add a branch for it.

---

## Daily use

Every command takes `--config <file>` (default: `topography.toml` in the repo root).

```bash
python tools/channel.py status                                  # each lane's queue, heartbeat, the lock, the STOP switch
python tools/channel.py request --lane codex --name login-form \
       --title "Add validation to the login form"              # opens an empty request with a correct ID
python tools/channel.py watch                                   # the coordinator's watcher (in the background)
python tools/channel.py lock status                             # who holds the shared resource
python tools/channel.py stop --reason "reviewing the last merge"  # kill switch on
python tools/channel.py resume                                  # kill switch off
python tools/channel.py reclaim --lane codex                    # take a stalled lane's waiting work
python tools/channel.py doctor                                  # check the setup for common mistakes
```

| Command | Flags | Notes |
|---|---|---|
| `setup` | `--refresh`, `--dry-run` | Never overwrites an existing file; `--refresh` regenerates only files that still carry the generated marker |
| `status` | | Shows `⚠` next to a lane whose heartbeat is stale while work waits |
| `request` | `--lane`, `--name`, `--title` (required); `--sender`, `--priority normal\|urgent`, `--after <id>`, `--force` | `--after` fills in the Prerequisite; `--force` ignores the queue limit; `--sender` defaults to the coordinator (any other sender gets a `Cc:` line) |
| `watch` | `--id <id> …`, `--lane <lane> …`, `--hours 12` | Exit codes: `0` a new result arrived · `2` an agent's heartbeat stalled · `1` timeout. The coordinator runs it in the background and wakes on its output |
| `lock` | `status` \| `acquire --agent <lane> --id <id>` \| `release --agent <lane>`; `--force` | `acquire` exits 1 if the lock or a matching process exists. `release --force` lets the coordinator remove someone else's stale lock (logged) |
| `stop` | `--reason "…"` | Writes `STOP.txt` and logs it; every agent (and the script worker) stops at its next loop step |
| `resume` | | Deletes `STOP.txt` and logs it |
| `reclaim` | `--lane` (required), `--id <id> …`, `--force` | Moves waiting requests to `coordinator/taken/`. Refuses while the lane's heartbeat is younger than `heartbeat_minutes`; log a deadline first, use `--force` after it passes |
| `doctor` | | Exits 1 if it finds a problem |

**What `doctor` checks:** the Python version (3.11+), that the repo and the channel exist, a warning if the channel is inside the repo (the agents' git commands would see it), the coordinator's worktree, **`ANTHROPIC_API_KEY` set in the environment (FAIL)**, `CHANNEL_WORKER_KEY` if there is a script lane, that every protected file exists, that the guard pre-commit hook is installed, and whether the STOP switch is on.

---

## Machine-enforced rules

The instruction files tell agents the rules. [`tools/guard.py`](../tools/guard.py) stops the most common slips even when an agent forgets them. The reasons are in [`FIELD-NOTES.md`](FIELD-NOTES.md#1-rules-only-a-machine-keeps).

**Git pre-commit hook (every agent, any tool).** Refuses a commit that changes, moves or deletes anything in `protected_files`.

```bash
python tools/guard.py install                    # repo + the coordinator's worktree
python tools/guard.py install --repo ~/other-checkout   # extra repositories or worktrees
```

`install` never overwrites an existing `pre-commit` hook, and writes nothing if the repo uses its own `core.hooksPath` (Husky, for example); it prints the line to add instead (and exits 1). The hook calls `guard.py` and your config by absolute path, so if you move either one, delete the hook and run `install` again.

**Claude Code hook.** A `PreToolUse` hook that blocks:

- `git add -A`, `git add --all`, `git add .`, `git add -u` without paths, `git commit -a` (explicit paths only)
- `git push --force` / `-f` / `--force-with-lease` / `--mirror` / `+branch`
- `git commit --no-verify` / `-n` / `-c core.hooksPath=…` (it would skip the pre-commit hook)
- setting `ANTHROPIC_API_KEY`
- writing, moving or deleting a protected file (edits, redirects, `rm`, `mv`, `cp`, `tee`, `sed -i`)
- writing into the channel while the STOP switch is on

It reads commands word by word, so `git -C repo push --force` is caught and a commit message that only mentions `git add -A` is not. It stops slips, not determination: a script that writes a protected file gets past it, and the git hook then refuses the commit.

Print the settings block and merge it into the coordinator's `.claude/settings.json` (project) or `~/.claude/settings.json` (user):

```bash
python tools/guard.py claude-hook --print-settings
```

**Checksums.** Prints the SHA256 of every protected file; agents compare it at the start and end of a task:

```bash
python tools/guard.py checksums
```

**A broken config.** The Claude Code hook fails open: if `topography.toml` can't be read, it prints the error and lets the tool call through, so a typo never locks every agent out of every tool. The git pre-commit hook and the other modes stop with the config error instead (exit 3), so commits are refused until you fix the config.

---

## Control panel

`topo ui` opens the channel as a page in your browser (from a clone: `python tools/ui_server.py`). It needs no extra packages, follows the channel's language and works on a phone screen.

```bash
topo ui --config topography.toml            # http://127.0.0.1:8765/, opens your browser
topo ui --port 9000 --no-browser            # another port; only print the address
```

It has two parts:

**The simple panel** (`/`) is a conversation with Codex, Claude or Antigravity, like their own apps.

- **Several agents can share a conversation.** Each message goes to the agent you pick: let Codex write, Claude review, Codex answer. An agent that joins or comes back is first told what was said since it last spoke (shortened if long) and which files changed; other agents' words reach it marked as information, not instructions. Its model is chosen when it joins.
- Choose the **thinking effort with every message** (low to highest). The conversation goes on with the new effort. Higher is slower and uses up your quota faster.
- You see what the agent runs and changes while it works, and can stop it. Only one agent works in the folder at a time.
- It runs the `codex`, `claude` and `agy` (Antigravity) commands installed on this computer, with your own sign-in. For `agy` over SSH, sign in once with `agy login --no-browser`. API keys in the environment are not passed on.
- **An agent started here changes files only in the project folder** (`repo`), and does not commit:

| | Codex | Claude | Antigravity |
|---|---|---|---|
| Changes files | in `repo` and the temp folder, enforced by Codex's operating-system sandbox | in `repo`, enforced by `--restricted` | in `repo`; writes elsewhere need an approval nobody gives here, so they are refused |
| Runs commands | yes, in that sandbox, without network | only where Claude Code's sandbox works: macOS, or Linux with `bubblewrap` and `socat`. Otherwise it edits files only, and the panel says why | no: its sandbox switches itself off without an error where it can't run |
| Reads files | anywhere your user can | in `repo` | in `repo`, by the same rule |
| Your own config, MCP servers | not loaded | not loaded | config is loaded (`agy` has no switch for it), so an `allow` rule of yours still applies; MCP tools are refused |

- Antigravity support follows the documentation of its CLI 1.6 and has not been run against the real program yet. Its model is the one chosen in `agy`.
- On Ubuntu 24.04 and later the stock AppArmor rule `bwrap-userns-restrict` can block Claude Code's sandbox even with both packages installed (`apply-seccomp: … Permission denied`). The panel tries the sandbox at start and then leaves Claude without a shell. Codex is not affected. Anthropic's [sandbox troubleshooting](https://code.claude.com/docs/en/sandbox-troubleshooting) describes an AppArmor profile that lifts the block; it applies to every program that uses bubblewrap, so weigh that first.
- `red_lines` and `protected_files` are passed to the agent, but nothing stops it from editing a protected file; the git hook refuses the commit.
- Conversations are kept in `<channel>/.chats/`, readable by you only.

**The advanced panel** (`/advanced`) is the channel itself.

- **Waiting for you:** stalled lanes, and results whose last word in the log isn't an `ACCEPT` or `FIX`. Reading a result shows the request beside it.
- **Lanes:** what waits, what is in progress, what is to be reviewed, the last heartbeat, a script lane's spending.
- **Buttons:** accept a result, ask for a fix (opens a request in the same lane and logs `FIX → <id>`), open a request, stop and resume all agents, take back a stalled lane's work. They act on the same files as `channel.py` and appear in the log as `User`. The queue limit and STOP apply here too. STOP also ends an answer being written in the simple panel.
- **Effort in conversations** on a lane sets what new conversations with that agent start with. An agent you opened in its own window keeps its own setting.

The panel listens on this computer only and refuses requests from other websites open in the same browser. It does not start the lanes' agents or edit the config.

**From your phone or another computer.** Put both devices on a VPN (Tailscale, WireGuard) and give the panel this computer's VPN address:

```bash
topo ui --host $(tailscale ip -4)           # prints a link with a key: open it once on each device
topo ui --host $(tailscale ip -4) --new-key # lost a device? replaces the key, old ones stop working
```

- The key is made on first use and kept in `~/.config/agent-topography/ui-key`, readable by you only. Whoever has it can give your agents work, so treat the link like a password.
- The panel speaks plain HTTP and relies on the VPN for encryption. It refuses public addresses and `0.0.0.0`. A home-network address works, but there the key crosses the network unencrypted.
- If the machine has a firewall, open the port on the VPN interface only, for example `sudo ufw allow in on tailscale0 to any port 8765 proto tcp`.
- No VPN? An SSH tunnel needs no key and no `--host`: `ssh -L 8765:127.0.0.1:8765 <server>`, then open `http://127.0.0.1:8765/`.
- Run as a service, it keeps the key out of its output and prints where the key file is.

---

## MCP server

`topo mcp` serves the channel as MCP tools over stdio. Nothing about the protocol changes: the tools read and write the same files as `channel.py`, in the channel's language, so an agent on MCP and an agent that edits files work side by side. Start the server from the config it should serve; it reloads the config on every call.

```bash
pipx install --force "agent-topography[mcp] @ git+https://github.com/Helyosfer/agent-topography"
# From a clone instead: pip install mcp, then use `python tools/mcp_server.py --config …` as the command.
claude mcp add topography -- topo mcp --config /path/to/topography.toml     # Claude Code
codex mcp add topography -- topo mcp --config /path/to/topography.toml      # Codex CLI
```

`topo mcp --print-config` prints these lines and the JSON below with absolute paths, which also work before `topo` is on PATH. Cursor, Gemini CLI and other clients take the usual JSON entry:

```json
{ "mcpServers": { "topography": { "command": "topo", "args": ["mcp", "--config", "/path/to/topography.toml"] } } }
```

| Who | Tool | What it does |
|---|---|---|
| everyone | `channel_status` | Every lane's queue, heartbeat and stall state; the STOP switch and the lock |
| | `channel_list` · `channel_read` · `channel_log` | List a folder, read a request or result, the last log lines |
| | `channel_doctor` | The `doctor` checks |
| coordinator | `channel_request` | Opens a filled-in request: goal and acceptance criteria are required; steps, invariants, read first, limits, do-not-touch, priority, prerequisite are optional |
| | `channel_wait` | Waits for new results or a stalled lane (up to 55 min per call); returns a cursor to pass back so nothing is missed between calls |
| | `channel_review` | Writes `ACCEPT` or `FIX → <id>` for a result to the log |
| | `channel_stop` · `channel_resume` · `channel_reclaim` · `channel_lock` | The switches |
| lane | `channel_take` | Resumes work in `working/`, else moves the next request whose prerequisite holds (urgent first) there; sets the heartbeat |
| | `channel_heartbeat` | Writes the heartbeat with the time |
| | `channel_submit_result` | Writes the result in the channel's format, archives the request, logs it, heartbeat idle |

The server enforces what it can: no request or result while STOP is on, the queue limit, valid IDs, one result per request in `working/`. It does not replace `guard.py`: an agent can still use its shell, so keep the hooks installed.

## The API worker (optional)

```bash
pip install anthropic
# key: Windows → tools/set-key.ps1   ·   macOS/Linux → export CHANNEL_WORKER_KEY=… in your shell profile
python tools/api-worker.py --config topography.toml --dry-run   # try it without calling the API
python tools/api-worker.py --config topography.toml --once      # handle one request and exit
python tools/api-worker.py --config topography.toml             # standing loop (checks every 60 s)
```

- With several `script` lanes, pick one with `--lane <lane>`; otherwise it takes the first.
- On Windows, `tools/start-worker.ps1 -Config .\topography.toml [-Lane haiku]` starts it in a hidden window and does nothing if one is already running for that lane.
- The worker takes its channel, language, model, budget and allowed roots from the config. Attachments (`- Attach: <path>` lines) are read only from under `repo`, `channel` and the coordinator's `worktree`, up to about 300k characters per request.
- Spending is recorded in the lane's `budget.json` from every call's actual usage. At `budget_usd` it takes no new request and writes `limit budget` to its heartbeat. Prices per model are at the top of `api-worker.py`; check them against the current price list. For any other model set `price_usd = [input, output]` ($ per 1M tokens) on the lane: without a price the worker refuses to start, because the cap could not work.
- It takes requests like any lane: urgent first, then oldest, and only once the prerequisite is `DONE`. Its result's first line carries the status the model reported (`PARTIAL` if it reported none).
- It honors the STOP switch: while `STOP.txt` exists it takes nothing new and its heartbeat says `stopped · STOP`. To stop it for good, end the process.
- Without a config file it also runs from flags or environment variables (`--channel` / `CHANNEL_DIR`, `--lane` / `WORKER_LANE`, `--language` / `WORKER_LANGUAGE`, `--allow` / `WORKER_ALLOWED_ROOTS`, `--model` / `WORKER_MODEL`, `--budget` / `WORKER_BUDGET_USD`, `--project` / `WORKER_PROJECT`). Precedence: command line > config file > environment > default.

The key is deliberately read from `CHANNEL_WORKER_KEY`, not `ANTHROPIC_API_KEY`: if the standard name sits in your environment, Claude Code itself may bill the API instead of your subscription. `doctor` reports it as a FAIL, and the Claude Code hook blocks commands that set it.

---

## Before you share

If you keep your own `topography.toml` public in a fork, it must contain **no secrets**: no keys, passwords, server addresses or personal emails. Paths and rules are fine. If in doubt, keep your real config under a name like `topography.local.toml` (`*.local.toml` is in `.gitignore`) and pass it with `--config topography.local.toml`. API keys never belong in any file in the repo; they live only in an environment variable.
