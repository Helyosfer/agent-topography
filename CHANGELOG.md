# Changelog

Notable changes to agent-topography. Versions follow `pyproject.toml`; each release is a git tag (`v3.0.0`) you can pin:
`uv tool install "agent-topography @ git+https://github.com/Helyosfer/agent-topography@v3.0.0"`.

Önemli değişiklikler. Sürümler `pyproject.toml`'daki numarayı izler; her sürüm sabitlenebilen bir git etiketidir (`v3.0.0`).

## Unreleased · Yayımlanmamış

### Fixed · Düzeltilen
- **guard:** moving a protected file away (`git mv`) passed the pre-commit hook; a folder in `protected_files` protected nothing.
  Dokunulmaz dosyayı `git mv` ile taşımak kancadan geçiyordu; `protected_files`'a yazılan klasör hiçbir şeyi korumuyordu.
- **guard:** missed `git -C … push --force`, `git push origin +main`, `git add ./`, `git commit -nm`, `rm` / `mv` / `sed -i` on protected files, and blocked commit messages that merely mention `git add -A`. It now reads commands word by word.
  Bu yazımları kaçırıyor, içinde yalnızca `git add -A` geçen commit mesajını ise engelliyordu; artık komutu sözcük sözcük okuyor.
- **guard install / doctor:** with `core.hooksPath` the hook was written where git never looks and `doctor` called it installed; from a worktree `doctor` never found it.
  `core.hooksPath` varken kanca git'in bakmadığı yere yazılıyor, `doctor` da "kurulu" diyordu; worktree'de ise kancayı hiç bulamıyordu.
- **status / watch:** a stalled lane went unnoticed if its request ID contained "limit" or "stopped" (`…-fix-rate-limit`).
  Kimliğinde "limit" ya da "stopped" geçen bir istekte duran şerit fark edilmiyordu.
- **lock:** on Linux, process names longer than 15 characters never matched `process_pattern`.
  Linux'ta 15 karakterden uzun süreç adları `process_pattern` ile hiç eşleşmiyordu.
- **IDs:** a coordinator called "Claude Code" produced IDs with a space, which broke prerequisites; IDs are now unique across lanes; `…-login-2` no longer counts as `…-login`.
  "Claude Code" adlı koordinatör boşluklu kimlik üretiyordu; kimlikler artık şeritler arasında da tekil; `…-login-2` artık `…-login` sayılmıyor.
- **worker:** ignored prerequisites and priority; its results never satisfied another request's prerequisite; charged Haiku prices whatever the model; signed the log as "Haiku" whatever the lane was called.
  Ön koşul ve önceliğe bakmıyordu; sonuçları başka isteğin ön koşulunu hiç karşılamıyordu; her modele Haiku fiyatı yazıyordu; günlüğü hep "Haiku" diye imzalıyordu.
- **mcp:** a `PARTIAL` kept in `working/` for after the quota reset looked idle, then stalled.
  Kota yenilenince sürmek üzere `isleniyor/`'da bırakılan iş önce boş, sonra durmuş görünüyordu.
- Commands before `setup` explain themselves instead of crashing (`watch` waited 12 hours); generated commands say `python3` where there is no `python`.
  `setup` öncesi komutlar çökmek yerine ne yapılacağını söylüyor (`watch` 12 saat bekliyordu); `python` olmayan makinede `python3` yazılıyor.

### Changed · Değişen
- **guard** also refuses `git commit -a` and `git add -u` without paths: the rule was always "explicit paths only".
  `git commit -a` ve yolsuz `git add -u` da reddediliyor: kural zaten "yalnız açık yollar"dı.
- **worker** refuses to start for a model without a known price; set the new `price_usd = [input, output]` on the lane.
  Fiyatı bilinmeyen modelde işçi başlamıyor; şeride yeni `price_usd = [girdi, çıktı]` alanını yaz.

### Added · Eklenen
- `topo ui`: a control panel in your browser. Stalled lanes and unreviewed results on top, every lane's work below; accept, ask for a fix, open a request, stop, resume, take work back. No extra packages.
  Tarayıcıda kontrol paneli. Üstte duran şeritler ve denetlenmemiş sonuçlar, altında şeritlerin işleri; kabul et, düzeltme iste, istek aç, durdur, sürdür, işi geri al. Ek paket gerekmez.
- The panel has a simple side: talk to Codex or Claude and choose the thinking effort with every message. Agents started there change files only in the project folder. The lanes moved to `/advanced`.
  Panelin normal yüzü: Codex ya da Claude ile konuş, düşünce gücünü her mesajda seç. Oradan başlatılan ajan yalnız proje klasöründe değişiklik yapar. Şeritler `/advanced` adresine taşındı.
- Several agents in one conversation: pick who answers each message; the others' words are passed on.
  Bir sohbette birden çok ajan: her mesajı kimin yanıtlayacağını seç; ötekilerin söyledikleri ona aktarılır.
- The simple panel also talks to Antigravity (`agy`), file edits only. Written from its documentation, not yet run against the real program.
  Normal panel Antigravity (`agy`) ile de konuşuyor, yalnız dosya düzenler. Belgelerine göre yazıldı, gerçek programla henüz denenmedi.
- `topo ui --host <VPN address>`: the panel from your phone, with a key; public addresses are refused.
  Panel telefonundan, anahtarla; herkese açık adresler reddedilir.
- A test suite (`tests/`) and CI on Linux, Windows and macOS. · Test takımı ve üç işletim sisteminde CI.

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
