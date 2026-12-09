# AI setup runbook

> **This file is written for an AI agent.** It tells you what to install on a new computer, and in what order, to prepare it for the way of working described in [`TOPOGRAPHY.md`](TOPOGRAPHY.md). If the user gave you this repo or the name of this file, follow the order below.

## Rules (read these first)

1. **Detect first, then install.** For every component, check whether it is already there; if it is, skip it. **Never overwrite** existing settings; merge into them.
2. **There are no secrets in this repo, and there never will be.** If a password, token, API key, SSH key or server address is needed, ask the user for it; never write it to a file or commit it.
3. **Logins and payments belong to the user.** The user signs in to accounts. Never enter a password or verification code, never buy anything. Where a login is needed, stop and ask the user.
4. **Install only what is on this list.** Don't add something because "it would be useful".
5. **Verify.** At the end of every step, show with a command that the installation works (version, list, connection). Never report as "installed" what you could not verify.
6. **Verify package IDs.** The `winget` and `npm` IDs below may have changed; check them with `winget search` / `npm view` first, then install.
7. **Report.** At the end, write in three parts what was installed, what was skipped (already there) and what is left for the user.

## Order

### 1. Prerequisites (Windows 11)

| Component | Why | Check | Install (verify the ID) |
|---|---|---|---|
| Git | Every repo | `git --version` | `winget install Git.Git` |
| GitHub CLI | Repos, CI | `gh --version` | `winget install GitHub.cli`, then `gh auth login` (the user) |
| Python 3.12 (3.11 at least) | `channel.py`, `guard.py`, the script worker | `py -3.12 --version` | `winget install Python.Python.3.12` |
| Node.js LTS | MCP servers (`npx`), Codex CLI | `node --version` | `winget install OpenJS.NodeJS.LTS` |
| uv | Python tools (graphify) | `uv --version` | `winget install astral-sh.uv` |

On macOS or Linux, use the system's package manager for the same components; the check commands are the same (`python3 --version` instead of `py`).

**Only if the user's project needs it** (ask the user):

| Component | Why | Install |
|---|---|---|
| Git LFS | Large binary assets | `winget install GitHub.GitLFS`, then `git lfs install` |
| Visual Studio 2022 + "Desktop development with C++" | C++ builds | `winget install Microsoft.VisualStudio.2022.Community`, then add the workload |
| Epic Games Launcher → Unreal Engine 5.x | Game engine projects | Install the launcher; **the user** signs in and downloads the engine |
| Blender | Making assets | `winget install BlenderFoundation.Blender` |

### 2. AI tools

| Tool | Role (see `TOPOGRAPHY.md` §3) | Install |
|---|---|---|
| **Claude Code** | Lead engineer and reviewer (coordinator) | Following Anthropic's official install instructions; the user signs in |
| **Codex** | Implementer; the read-only lane | `npm install -g @openai/codex` (verify the package name); the user signs in |
| **Antigravity** | Browser research lane | From Google's official download page; the user signs in |
| **Anthropic Python SDK** | The script worker (optional) | `py -3.12 -m pip install anthropic` |

### 3. Claude Code settings

1. Add the **marketplaces** in [`manifest/claude-plugins.json`](../manifest/claude-plugins.json), then enable the **plugins**. Read the existing `~/.claude/settings.json` and add only the missing keys (`enabledPlugins`, `extraKnownMarketplaces`); change no other setting.
2. After installing, show the plugin list (`claude plugin list` or the equivalent).

### 4. MCP servers

- **Project MCPs:** if the project has its own `.mcp.json`, use that. Example: [`manifest/mcp.json`](../manifest/mcp.json) (Unreal MCP and Hugging Face). Copy it into the project only if the user's project needs it.
- **Unreal MCP** works only while Unreal Editor is **open**; do the first test together with the user.
- **User-level MCPs:** [`manifest/mcp-user.md`](../manifest/mcp-user.md). Most need a sign-in; for each one, show the user the connector screen in the Claude app, and the user signs in.

### 5. Skills

See [`manifest/skills.md`](../manifest/skills.md). Never install a skill **by guessing** when you don't know its source; ask the user.

### 6. The channel

Read [`CUSTOMIZE.md`](CUSTOMIZE.md). Fill in [`topography.toml`](../topography.toml) together with the user:

- `language`: `"en"` or `"tr"` (the language of the generated instructions and folder names; ask which one the user wants)
- `[project]`: the project and the channel folder (keep the channel **outside** the repo)
- `[coordinator]`: the coordinating agent, and a separate `worktree` if a lane will also write to the repo
- `[[agent]]`: the agents the user actually has, and their types (`implementer`, `read-only`, `research`, `script`); `stop_with` for lanes that share a subscription
- `[rules]`: the test command, the project's own red lines, any `protected_files`, and `[rules.lock]` if there is a heavy resource only one agent may use at a time

Never fill in a field you don't know by guessing; ask. If the user wants to keep the config private, save it as `topography.local.toml` (git ignores it) and add `--config topography.local.toml` to every command below.

Then run these, in order, and show the output of each:

```
python tools/channel.py setup --dry-run
python tools/channel.py setup
python tools/channel.py doctor
python tools/guard.py install
```

- `setup --dry-run` writes nothing; show the user what it would create, and fix any unfilled `<…>` placeholders it warns about before the real `setup`.
- `doctor` must end with "No problems found." If it reports `ANTHROPIC_API_KEY is set`, tell the user to remove that variable; don't remove it yourself without asking. Warnings (a missing worktree, `CHANNEL_WORKER_KEY` not set) go into your report.
- `guard.py install` never overwrites an existing pre-commit hook. If it prints a line to add to one, show it to the user instead of editing the hook yourself.
- If the coordinator is Claude Code, run `python tools/guard.py claude-hook --print-settings` and show the block to the user. Merge it into the settings file only with the user's agreement, adding to what is there and changing nothing else.

At the end of `setup`, give the user the `START.md` paths it printed; **the user** pastes each text into its agent. If the API script worker will be used, **the user** enters the key (Windows: `tools\set-key.ps1`; macOS/Linux: an `export CHANNEL_WORKER_KEY=…` line in their shell profile); you never see the key. Then `python tools/api-worker.py --config topography.toml --dry-run` checks the worker without calling the API.

### 7. Final check

Give the user this table (for every row: "already there / installed / left for the user / skipped"):

| Item | State |
|---|---|
| Prerequisites | |
| Claude Code + plugins | |
| Codex | |
| Antigravity | |
| MCPs | |
| Skills | |
| Channel (`setup`, `doctor`, guard hook) | |

For every item left for the user, write one line: what, where, and why you can't do it.
