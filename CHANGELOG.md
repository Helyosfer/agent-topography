# Changelog

Notable changes to agent-topography. Versions follow `pyproject.toml`; each release is a git tag (`v3.0.0`) you can pin:
`uv tool install "agent-topography @ git+https://github.com/Helyosfer/agent-topography@v3.0.0"`.

Önemli değişiklikler. Sürümler `pyproject.toml`'daki numarayı izler; her sürüm sabitlenebilen bir git etiketidir (`v3.0.0`).

## Unreleased · Yayımlanmamış

### Docs · Belgeler
- New §15 in [TOPOGRAPHY](docs/TOPOGRAPHY.md#15-machines-the-home-server-and-the-rented-vps) / [TOPOGRAFİ](docs/tr/TOPOGRAFI.md#15-makineler-evdeki-sunucu-ve-kiralık-vps): the machines behind the setup. A home server reached over a private network with no open ports, a rented VPS for internet-facing services, where the channel and the script worker live, a `systemd` unit for `topo worker`, and red lines for servers. No addresses, user names, keys or passwords.
  Yeni §15: düzenin arkasındaki makineler. Port açmadan özel ağla ulaşılan ev sunucusu, internete açık servisler için kiralık VPS, kanalın ve betik işçinin yeri, `topo worker` için `systemd` birimi ve sunucular için kırmızı çizgiler. Adres, kullanıcı adı, anahtar ya da parola yok.

## 3.0.0 · 2026-12-09

First installable release. · İlk kurulabilir sürüm.

- `topo` command (`pipx` / `uv tool install`): `init`, `setup`, `status`, `request`, `watch`, `lock`, `stop`, `resume`, `reclaim`, `doctor`.
- One config file, `topography.toml`, generates the whole channel in English or Turkish (`language = "en" | "tr"`).
- `topo guard`: machine-enforced rules as a git pre-commit hook and a Claude Code hook (`git add -A`, force-push, `--no-verify`, `ANTHROPIC_API_KEY`, protected files, writing to the channel while STOP is on).
- `topo mcp`: the channel as MCP tools for Claude Code, Codex, Cursor, Gemini CLI and other MCP clients (`[mcp]` extra).
- `topo worker`: the budget-capped Claude API script worker (`[worker]` extra).
- [`INSTALL.md`](INSTALL.md): one line to paste into an AI coding agent, which then sets everything up.
- Ready-made configs in [`examples/`](examples): two agents, five agents, Turkish, Codex as coordinator.
