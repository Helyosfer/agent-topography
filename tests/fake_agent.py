"""Stands in for the codex, claude and agy (Antigravity) commands: speaks their JSON lines, does what the prompt says.

  python fake_agent.py codex|claude|antigravity <the real command's arguments>      (the prompt comes on stdin)
Every call is appended to $FAKE_LOG, so tests can check how the real tool would have been started.
"""
import json
import os
import pathlib
import sys
import time

tool, args = sys.argv[1], sys.argv[2:]
prompt = sys.stdin.read()
if tool == "antigravity":   # its prompts are JSON lines
    prompt = json.loads(prompt)["message"]["content"]
with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as f:
    f.write(json.dumps({"tool": tool, "args": args, "prompt": prompt, "cwd": os.getcwd(),
                        "keys": [k for k in os.environ if k in ("ANTHROPIC_API_KEY", "CHANNEL_WORKER_KEY")]}) + "\n")
SESSION = "01a29cf0-0520-7713-bd73-091963374511"


def say(**event):
    print(json.dumps(event), flush=True)


last = prompt.strip().splitlines()[-1]
if last == "write from the shell":   # changes no event tells about
    pathlib.Path("new file.txt").write_text("x")
    pathlib.Path("data/x.csv").write_text("changed again")
if tool == "codex":
    print("WARNING: not JSON, must be ignored", flush=True)
    say(type="thread.started", thread_id=SESSION)
    if last == "fail":
        say(type="turn.failed", error={"message": "usage limit reached"})
        sys.exit(1)
    say(type="item.started", item={"id": "1", "type": "command_execution", "command": "/bin/bash -lc 'npm test'", "status": "in_progress"})
    if last == "slow":
        time.sleep(60)
    say(type="item.completed", item={"id": "1", "type": "command_execution", "command": "/bin/bash -lc 'npm test'", "exit_code": 0, "status": "completed"})
    path = str(pathlib.Path("free.txt").resolve())
    say(type="item.completed", item={"id": "2", "type": "file_change", "changes": [{"path": path, "kind": "update"}], "status": "completed"})
    say(type="item.completed", item={"id": "3", "type": "agent_message", "text": f"codex: {last}"})
    say(type="turn.completed", usage={})
elif tool == "antigravity":
    def step(index, kind, state, **more):
        say(event="step_update", step_update={"conversation_id": SESSION, "step_index": index, "state": state, "step_type": kind, **more})
    if last == "crash":
        # What agy 1.6.2 does when nobody is signed in.
        print("Error: authentication required. Run 'agy' to log in, then retry.", file=sys.stderr)
        say(event="result", result={"conversation_id": "", "status": "ERROR", "response": "", "error": "authentication failed or timed out"})
        sys.exit(1)
    say(event="init", conversation_id=SESSION, init={"cwd": os.getcwd(), "tools": ["run_command", "write_to_file"]})
    step(0, "user_input", "DONE")
    for part in ("antigravity: ", last):
        step(1, "agent_response", "ACTIVE", text_delta=part)
    step(1, "agent_response", "DONE")
    step(2, "tool", "ACTIVE", tool_name="run_command", tool_info={"name": "run_command", "parameters": {"CommandLine": "npm test"}})
    step(2, "tool", "DONE", tool_name="run_command", tool_info={"name": "run_command", "parameters": {"CommandLine": "npm test"},
                                                              "error": {"type": "permission", "message": "denied"}})
    pathlib.Path("free.txt").write_text(f"changed for {last}")
    failed = last == "fail"
    say(event="result", result={"conversation_id": SESSION, "status": "ERROR" if failed else "SUCCESS", "response": f"antigravity: {last}",
                                **({"error": "quota reached"} if failed else {})})
else:
    say(type="system", subtype="init", session_id=SESSION)
    if last == "crash":
        print("something broke", file=sys.stderr)
        sys.exit(1)
    for part in ("claude: ", last):
        say(type="stream_event", event={"type": "content_block_delta", "delta": {"type": "text_delta", "text": part}})
    say(type="assistant", message={"content": [{"type": "text", "text": f"claude: {last}"},
                                               {"type": "tool_use", "id": "t1", "name": "Edit", "input": {"file_path": os.path.abspath("free.txt")}}]})
    say(type="user", message={"content": [{"type": "tool_result", "tool_use_id": "t1", "is_error": last == "outside"}]})
    say(type="result", subtype="success", is_error=last == "fail", result="limit reached" if last == "fail" else "ok", session_id=SESSION)
