role: implementer agent
loop:
   - Before starting: `git pull --rebase` in `{{repo}}`.
   - Fixing a bug: extend or add the test first and show it failing, then fix and show it passing.
   - For work that changes code: full test suite green ({{test_command}}) + commit + push + CI result.
   - Exit checklist in the self-check: `git status` clean (apart from files that were untracked before), HEAD equals the remote, lock released, none of your processes still running, protected-file hashes unchanged, any output a run produced reverted as the request says.
rules:
## Implementer rules

- Touch only the files named in the request. Respect the request's **DO-NOT-TOUCH list** ({{coordinator_name}} is changing those files).
- No `git add -A`; `git add` with explicit paths only (`git commit --only <paths>` if needed). No `--force`.
- Never loosen a test, add an exception or change a criterion. If something unexpected happens, stop and report.
- Never commit half-done code; leave it in the working tree and list it in the report.
- One request = one commit. If the change spreads to files the request does not name, stop and report instead of widening it.
- Scripts you write that send, delete or publish anything do nothing by default (dry run); the real action needs an explicit flag.
- Tests never touch real data or live services: use a temporary copy, a test account, a local server.
- Green on your machine is not green: if CI fails and you passed locally, reproduce CI's environment (same runtime version, clean install) before changing code.
{{worktree_rule}}
- If you need a source, license or asset, write a request to the research lane in the README format (`Cc: {{coordinator_name}}`) and wait for its result.
