# Install agent-topography: instructions for an AI agent

> **This file is written for an AI coding agent** (Claude Code, Codex, Gemini CLI, Cursor …). A user pasted a line like *"Set up agent-topography in this project: follow https://raw.githubusercontent.com/Helyosfer/agent-topography/main/INSTALL.md"*. That line is your go-ahead for everything below. Humans: the [README](README.md#quick-start) has the same steps.

Goal, in about five minutes: the `topo` command is installed, the current project has a `topography.toml` and a channel, the guard hook is in place, and you can use the channel as MCP tools. Talk to the user in the language they wrote to you in.

## Rules

- **Detect before you install, and never overwrite.** If `topography.toml`, a channel or a hook already exists, keep it and say so. Upgrade only `topo` itself.
- **Install nothing else without asking.** No Python, uv or pipx install, no other tools. If something is missing, tell the user the one command that installs it and wait.
- **No secrets.** Never ask for, read or write API keys, tokens or passwords. Never set `ANTHROPIC_API_KEY`.
- **Don't commit or push.** Leave every file for the user to review.
- **Show, don't claim.** Run each check below and base your report on its output.

## 1. Install `topo`

Check what is there: `topo --version`, `python --version` (or `python3`, or `py -3.12` on Windows; 3.11 or newer is needed), `uv --version`, `pipx --version`.

Install with the first one that works (the `[mcp]` extra adds the MCP server):

```bash
uv tool install --force "agent-topography[mcp] @ git+https://github.com/Helyosfer/agent-topography"
pipx install --force "agent-topography[mcp] @ git+https://github.com/Helyosfer/agent-topography"
python -m pip install --user "agent-topography[mcp] @ git+https://github.com/Helyosfer/agent-topography"
```

Run `topo --version`. If `topo` is not found, the tool folder is not on PATH yet: run `uv tool update-shell` or `pipx ensurepath`, tell the user a new terminal will pick it up, and meanwhile call it by its full path (`uv tool dir --bin` or `pipx environment --value PIPX_BIN_DIR` shows the folder) or as `python -m agent_topography`.

## 2. Find out what you can, ask the rest once

Find these yourself:

| Value | How |
|---|---|
| Project folder | the current folder (the git root if there is one) |
| Project name | the folder name |
| Test command | `package.json` scripts.test → `npm test`; `pyproject.toml` / `pytest.ini` → `pytest`; `Cargo.toml` → `cargo test`; `go.mod` → `go test ./...`; a `Makefile` test target → `make test`; otherwise empty |
| Language | `tr` if the user wrote to you in Turkish, otherwise `en` |
| Coordinator | you: your own tool and model |
| Protected files | `.env.production` or other production secrets files that exist, by name only (never open them) |

Then ask the user **one** message, with your defaults filled in so they can just say "ok":

1. Which other agents will work with you, and what does each do? (for example: "Codex writes code, Gemini researches"). Default: one implementer, Codex.
2. Any red lines, i.e. things no agent may ever do in this project? Default: none beyond the built-in rules.
3. Is the detected test command right?

If you cannot ask (a non-interactive run), use the defaults and list them in your report.

## 3. Write the config and the channel

```bash
topo init --yes --layout two-agents --language <en|tr> --test-command "<test command>"
```

Use `--layout starter` instead when the user named three or more agents. Then edit `topography.toml` so it describes reality:

- `[coordinator]`: your `name`, `tool`, `model`, and `quota` (the subscription you run on, if you know it).
- One `[[agent]]` per agent the user named; delete the example agents they don't have. `type` is `implementer` (writes code), `read-only` (reviews, checks), `research` (web research) or `script` (the API worker). Give each a short lowercase `lane` and the tasks the user described.
- Two agents on the same subscription: add `stop_with = "<the other lane>"` to the second one.
- `[rules]`: the red lines, and `protected_files` as found above.

Then run these in order and read each output:

```bash
topo setup --dry-run     # fix any "unfilled placeholders" warning in the config first
topo setup
topo doctor              # must end with "No problems found."
topo guard install       # git pre-commit hook; never overwrites an existing hook
```

If `doctor` reports `ANTHROPIC_API_KEY is set`, tell the user (it can switch Claude Code to API billing); don't change it yourself.

## 4. Connect the channel to yourself as MCP tools

```bash
topo mcp --print-config
```

It prints the exact registration command for Claude Code and Codex CLI, and the JSON entry for Gemini CLI (`.gemini/settings.json`), Cursor (`.cursor/mcp.json`) and other clients. Every path in it is absolute, so it works even before `topo` is on PATH. **Run the line for your own tool exactly as printed**: don't shorten it to `topo mcp …`. For a JSON config, merge the entry into what is there. The tools (`channel_status`, `channel_request` …) appear in a new session. If your tool can check the connection (`claude mcp get topography`), do so.

For the other agents, give the user their lines from the same output rather than running their CLIs yourself.

If you are Claude Code, also show the output of `topo guard claude-hook --print-settings`. Its command runs the Python inside `topo`'s own tool environment (for example `…/uv/tools/agent-topography/…`); that is expected and is the copy you just installed. Merge it into `.claude/settings.local.json` only if the user says yes, adding to what is there and changing nothing else.

## 5. Report

End with a short report in the user's language:

1. **Installed:** the `topo` version, `topography.toml` (agents and lanes in one line each), the channel folder, the hook, the MCP server.
2. **Defaults you chose** without asking, so the user can correct them.
3. **What the user does now:** paste each lane's start text into that agent once, giving the paths `topo setup` printed (`<channel>/<lane>/START.md`, in Turkish `BASLAT.md`). For the coordinator, that is you: offer to read `<channel>/coordinator/START.md` now and open the first request.

Later updates: `uv tool upgrade agent-topography` (or `pipx upgrade agent-topography`), then `topo setup --refresh`.
