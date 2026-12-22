"""topo — the installed command for agent-topography.

  topo init | setup | status | request | watch | lock | stop | resume | reclaim | doctor   (channel.py)
  topo guard  install | pre-commit | claude-hook | checksums                              (guard.py)
  topo worker --config topography.toml [--lane haiku] [--once] [--dry-run]                (api-worker.py)
  topo ui     [--config topography.toml] [--port 8765] [--host <VPN address>]   the control panel (ui_server.py)
  topo mcp    [--config topography.toml]   the channel as MCP tools over stdio            (mcp_server.py)

In a clone of the repo the same tools run as `python tools/channel.py …`; this wrapper only routes.
"""
from __future__ import annotations

import importlib
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent


def _load(name: str):
    # The tools import each other as top-level modules ("import channel"), as they do in tools/.
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    return importlib.import_module(name)


def main() -> int:
    argv = sys.argv[1:]
    if argv and argv[0] in ("-V", "--version"):
        from importlib.metadata import version
        print(f"agent-topography {version('agent-topography')}")
        return 0
    if argv and argv[0] == "guard":
        sys.argv = ["topo guard", *argv[1:]]
        return _load("guard").main()
    if argv and argv[0] == "mcp":
        sys.argv = ["topo mcp", *argv[1:]]
        return _load("mcp_server").main()
    if argv and argv[0] == "ui":
        sys.argv = ["topo ui", *argv[1:]]
        return _load("ui_server").main()
    if argv and argv[0] == "worker":
        sys.argv = ["topo worker", *argv[1:]]
        _load("api_worker").main()
        return 0
    sys.argv = ["topo", *argv]
    return _load("channel").main()


if __name__ == "__main__":
    sys.exit(main())
