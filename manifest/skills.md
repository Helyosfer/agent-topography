# Skills

Skill sources are not kept in this repo (they may contain third-party content). This page says **which skills are used** and **where they come from**.

## From plugins ([`claude-plugins.json`](claude-plugins.json))

| Plugin | Contains |
|---|---|
| `superpowers` | Process skills: brainstorming, writing plans, test first, systematic debugging, code review, verification |
| `antislop` | Cleaning up writing and UI that reads as AI-generated |
| `tavily`, `exa`, `youdotcom-agent-skills` | Web search and research |

## Installed separately

| Skill | Source | Note |
|---|---|---|
| `graphify` | Python package `graphifyy` (`uv tool install graphifyy`; check the name) | After installing, confirm it is under `~/.claude/skills/graphify/`. Its output (`graphify-out/`) is never committed |

## Project skills (example)

Project-specific skills live in the project's own `.claude/skills/` folder and travel with the repo. The example from this setup:

| Skill | What for |
|---|---|
| `player-eye` | When a series of packages is done, reviews the game like a first-time player (bot gameplay traces, targeted frames, a UX checklist); writes findings with severity and evidence and changes no code. It also carries the red lines into every new session unchanged |

## Unknown sources

Never install a skill by guessing for one that exists on the user's machine but whose source is not recorded here; ask the user, or have them copy it from the old machine (`~/.claude/skills/<name>`).
