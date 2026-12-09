# Field notes: rules that came from incidents

**Every rule in this repo exists because something went wrong without it.** This page collects the practices that proved themselves across several of my projects (a game, web apps, a mail tool, a bot, a video pipeline) and says, for each one, what happened, what the rule is now, and where the repo enforces it.

In December 2026 I reviewed my other projects and agent configurations for practices the topography did not have yet. About 50 candidates came out. The ones below were added; the ones at the end were deliberately left out, with the reason.

Legend for "Enforced by":
**tool** = a command or hook refuses or detects it · **template** = written into every generated instruction file · **doc** = guidance only

---

## 1. Rules only a machine keeps

The biggest gap was simple: every rule lived in prose. An agent that forgets a sentence breaks the rule. Now the most common slips are refused by code.

| Rule | What happened | Enforced by |
|---|---|---|
| No `git add -A`; explicit paths only | A commit swept up another agent's half-finished files | **tool** `guard.py claude-hook` + template |
| No force-push, no `--no-verify` | History rewrites after a context compaction dropped a standing rule | **tool** `guard.py claude-hook` |
| Protected files never change | A launch without the right flags rewrote a user settings file; no backup existed | **tool** `guard.py pre-commit` (any agent, any tool) + `guard.py checksums` + template |
| `ANTHROPIC_API_KEY` is never set | With that variable set, Claude Code can bill the API instead of the subscription | **tool** `guard.py claude-hook`, `channel.py doctor` |
| Kill switch | Stopping five agents by hand means five windows and five chances to miss one | **tool** `channel.py stop` / `resume` + template (every loop checks `STOP.txt`; so does the script worker) |

`guard.py install` puts the pre-commit hook into the repo and the coordinator's worktree; `guard.py claude-hook --print-settings` prints the Claude Code hook block. On a broken config file the Claude Code hook fails open (loudly), so a typo never locks every agent out of every tool; the git pre-commit hook fails closed, so nothing is committed until the config is fixed.

**Lesson:** standing rules belong in files the agent reads every session (instruction files, project memory) or in hooks, never only in chat. A context compaction silently drops chat.

## 2. Honest results

| Rule | Why | Enforced by |
|---|---|---|
| **A correct STOPPED is a success** and gets ACCEPT. If the request was wrong, the coordinator says so in the log as its own mistake. "No change needed" is a valid result. | Agents punished for stopping learn to push through. Two stops in one evening (a wrong scale in a spec, real brand logos inside a "CC0" texture) were both right. | template (README, coordinator kickoff) |
| **Stop on surprise.** Unexpected error, failing test, a file not where the request says, work spreading beyond the request: undo your own unfinished changes and report. | Weaker models drift when they improvise. A large prompt handed to a mid-tier model came back half-done with 66 uncommitted files; small numbered tasks with a "stop on surprise" rule fixed it. | template |
| **One request = one commit.** If the change spreads to files the request does not name, stop. | Keeps every change reviewable and revertible. | template (implementer) |
| **"Not verified" section** in every result: what the report does not prove (not run, not tested, estimated). | A security review that listed "not done: bot not started, no live calls" was more useful than one that did not. | template (result format) |
| **The incoming session trusts nothing.** It reruns the full tests and checks that claimed outputs exist before continuing. | A takeover found that a previous agent's "fourth round" had produced no files at all. | template (coordinator kickoff, handoff) |
| **Bug fixes start with a failing test.** | Proves the test can catch the bug, and that the fix fixed it. | template (implementer) |
| **Green locally is not green.** If CI fails and your machine passes, reproduce CI's environment first. | Type checks passed on a newer local runtime and failed in CI on the older one. | template (implementer) |

## 3. Who may decide what

| Rule | Why | Enforced by |
|---|---|---|
| **No model-shopping.** A task one agent refuses is never re-offered to another agent or model; the coordinator takes it to the user. | A refusal is a safety signal. Routing around it to whichever model complies defeats it. A parallel model once refused a task; the task was voided, not reassigned. | template (README, coordinator) |
| **No laundering through lanes.** Out-of-scope work cannot be done by asking another lane; lane-to-lane requests carry `Cc: coordinator`. | Stops a read-only agent from getting a write-capable one to do what it may not. | template (v2 already) |
| **Research collects evidence; it does not decide.** Comparisons end with options and trade-offs. | Keeps product, legal and licensing calls with the user. | template (research) |
| **Research never blocks the work.** Each source request states the question it answers; if a source is missing, look for another that answers the same question; meanwhile the number is used as ESTIMATE. | Slow external research stays off the critical path. | template (research) |
| **Ask only at red lines.** Inside the mandate, agents pick the reasonable option and log the reason. Steps only the user can take are reported as information, not asked as questions. | Constant questions make unattended runs impossible. | template (coordinator) |
| **Decisions waiting for the user** and **tried and rejected (don't propose again)** are sections of the handoff file. | A rejected feature was proposed again weeks later; pending deletions and system changes were never meant to be done by an agent. | template (handoff) |

## 4. Keeping the channel alive

| Rule | What happened | Enforced by |
|---|---|---|
| **Reclaiming a stalled lane:** log a deadline ("if no heartbeat by 15:30, I take P72"), then move its waiting work to `coordinator/taken/` and do it yourself. The result credits both ("code: lane, verification: coordinator"). | A lane was stopped mid-run by its usage limit and left a stale lock; the coordinator confirmed no process was running, removed the lock and finished the job. | **tool** `channel.py reclaim` (refuses while the heartbeat is fresh) |
| **Dependent lanes stop together.** A lane that shares a quota pool or a work chain with another stops when that one says `limit` or `stopped`. | A read-only lane kept idling on a shared quota while its upstream was down. | **tool** `stop_with = "<lane>"` in the config generates the rule |
| **Exit checklist** after every job: `git status` clean, HEAD equals the remote, lock released, no own processes left, protected-file hashes unchanged, run outputs reverted. | Side effects left in a shared tree were found by the next agent, not by the one that caused them. | template (implementer) |
| **Leave nothing running.** No background process, scheduled task or polling automation outlives the work. | An implementer's 5-minute polling automation kept running after its queue was empty; a worker was stopped at the user's request. | template |
| **Quota ladder for the coordinator.** At 90% of its own window: log, commit, push, update the handoff, and schedule the next session for just after the reset. Work too big for what is left is split into halves, each tested and pushed. | The coordinator had the 90% rule for others but not for itself. | template (coordinator) |
| **Context hygiene** stays at 35% / 40%. | v2. | template |

## 5. Requests that can be checked

| Practice | Why | Enforced by |
|---|---|---|
| **Read first:** point the request at a past commit or file that solved the same kind of problem. | Cuts exploration tokens; the agent starts from a known-good pattern. | template (request format) |
| **Invariants:** numbers that must come out exactly the same (test counts, bot baselines, locked data), checked before and after. | "Nothing else broke" becomes a diff, not an opinion. A scene change was accepted with "locked-data difference: 0". | template (request format) |
| **Measurements over impressions:** loudness in LUFS instead of "sounds fine", contrast as a ratio, text height in pixels. | Agents cannot reliably see or hear. Numbers make ACCEPT / FIX objective. | template (coordinator) + doc |
| **Freshness audits** by a read-only lane: `file:line \| what it says \| the truth (commit or log line) \| fix`. | Long-lived handoff docs decay, and wrong numbers mislead every later agent. A commit message once claimed numbers that were step counts, not the stated metric. | template (read-only) |

## 6. Side effects and money

| Rule | Why | Enforced by |
|---|---|---|
| **Scripts with side effects are dry-run by default.** Sending, deleting or publishing needs an explicit flag; caps live in config and a CLI flag cannot raise them. | An agent that runs a script by mistake then does nothing harmful. | template (implementer) |
| **Tests never touch real data or live services:** temporary copy, test account, local server. Never run a live bot's token locally (two instances answer twice). | — | template (implementer) |
| **Nothing that spends money or credits** beyond what the request allows, with a cost estimate first. Reuse, and regenerate only the broken part. | A video fix cost 108 credits by regenerating one segment instead of 1,032 for the whole. | template |
| **API workers have dollar budgets**, separate from subscription quotas, recorded from every call's actual usage on the one path every call goes through. | An audit found a cost cap that one code path (failed requests) never updated. | **tool** `api-worker.py` (`budget.json`, `budget_usd`) |
| **Keys are entered by the human, never seen by an agent:** hidden input, stored per user, own variable name. | — | **tool** `set-key.ps1` |
| **One writer per state.** When a job moves to another machine, rename the old state file and leave a "don't run here" tombstone. Don't sync a channel through a cloud drive with two writers. | Two state databases would have meant double sends. | doc |
| **Terms of service before 24/7 bots.** Consumer subscriptions may restrict automated use; a spend-capped API key is the robust option for a headless runner. | A research lane found this before a server move. | doc |

## 7. Recipes worth copying (not built in)

These are project-shaped, so the repo describes them instead of shipping them:

- **Test name allowlist + reference drift gate.** The full test fails if any of ~70 named tests is missing from the report (an agent cannot pass by deleting a test) and warns when a calibrated value drifts more than 1% from `reference.txt`.
- **Full test in a throwaway copy** of the project, so test runs never pollute the shared tree.
- **Tracked-dependency check:** compare the build's list of referenced files with `git ls-files`; fail on anything shipped but untracked. It caught 16 shipped assets git did not track.
- **Ratchet gate for swallowed errors:** fingerprint every broad `except` into a committed baseline; CI fails on any new one, and the baseline can only shrink.
- **Shadow mode before automation goes live:** log decisions only, measure against a human-checked gold set, keep an empty-variable kill switch.
- **A verifier whose output is safe to share:** only counts and yes/no answers, exit 1 on any failure or skipped check.
- **Screenshot budget for visual review:** read logs first, then contact sheets, then at most ~12 full frames per round; split the rest across sub-agents.

## 8. Evaluated and left out

| Candidate | Why it is not here |
|---|---|
| A typed two-layer guard for an LLM that replies to email | It protects an application, not an agent team. The idea (model output never acts without an independent code check) is in §1 in spirit. |
| Claude Code auto-mode trust settings | Personal, tool-specific and changes often; `guard.py` covers the portable part. |
| Deploy runbook (backup, staged rollout) | Belongs to each project's own docs. |
| Provenance gate for sensitive religious content | Domain-specific. |
| Machine rebuild runbook | Personal setup, not a team protocol. |
| Keep-awake script, redirect files for moved lanes | Too small to need a rule. |
| "Two models only, no auto-running review hooks" | A preference of one project, and it conflicts with shipping `guard.py`. |
