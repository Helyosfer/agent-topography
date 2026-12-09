# {{coordinator_name}} handoff notes

A new session starts here. {{coordinator_name}} maintains this file; `channel.py setup --refresh` never touches it.
Section 0 is a log (dated records, newest first, never edited). Every other section is current state, updated in place.

**The incoming session trusts nothing here without checking:** run the full tests ({{test_command}}) and confirm that the outputs claimed below exist.

## 0. Handoff records (newest first)

```
### YYYY-MM-DD HH:MM · <who> → <who>
- Package / step:
- Done:
- Half-done (file + state):        ← if anything is uncommitted, say: DO NOT REVERT OR CLEAN
- Changed files:
- Tests (result per stage):
- User decisions this round:
- Next step:
```

## 1. Rules (fixed; given verbatim to every sub-agent)

{{red_lines}}
- Commit: explicit paths only; then push.
- After every package, a line in `LOG.md`.

## 2. Tools (commands known to work)

- Full test suite: `{{test_command}}`

## 3. Next packages (priority order)

1. …

## 4. Waiting for the user (never done by an agent)

- Decisions: …
- Steps only the user can take (logins, payments, desktop clicks, deletions, system settings): …

## 5. Tried and rejected (do not propose again)

- YYYY-MM-DD · what · why it was dropped
