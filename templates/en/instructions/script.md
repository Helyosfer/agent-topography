{{generated}}
# {{agent_name}} lane (script worker)

This lane is not a chat agent but the `tools/api-worker.py` script ({{agent_model}}, {{agent_quota}}). It checks its queue every 60 seconds: sends the request in `inbox/` plus the files named on `- Attach: <path>` lines to the model, writes the answer to `results/<id>.RESULT.md`, moves the request to `archive/` and appends a line to `LOG.md`. {{coordinator_name}} reviews its results like any other lane.

## Suitable work

{{tasks}}

## Start

```
python {{api_worker}} --config {{config}} --lane {{lane}}            # standing loop
python {{api_worker}} --config {{config}} --lane {{lane}} --dry-run  # try without calling the API
```

## Rules

- **Scope:** reads and writes text only. Changes no files; no git, no browser. Attachments are read only from under `{{repo}}` and `{{channel}}` (about 300k characters at most).
- **Budget:** `budget.json`; cap **{{budget}} $**. At the cap it takes no new request and the heartbeat says `limit budget`.
- **Key:** only the `CHANNEL_WORKER_KEY` environment variable (Windows: `tools/set-key.ps1`; macOS/Linux: `export` in your shell profile). Never in a file, request or chat. The name `ANTHROPIC_API_KEY` is deliberately not used: if that variable is set, Claude Code itself may switch from your subscription to API billing.
- **Request format:** the README format; one line per attachment: `- Attach: /full/path/file.md`.
