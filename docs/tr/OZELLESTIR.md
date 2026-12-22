# Kendi düzenini kur

Bu depo bir kişinin düzenini anlatıyor ([`TOPOGRAFI.md`](TOPOGRAFI.md)). Bu sayfa ise **senin** düzenini kurmanı anlatıyor: kendi projen, kendi abonelikleriyle hangi ajanlara sahipsen onlar, kendi kuralların.

Düzenleyeceğin tek dosya [`topography.toml`](../../topography.toml). Gerisini [`tools/channel.py`](../../tools/channel.py) üretir: kanal klasörünü, rol tablosunu, her ajanın talimatını ve her ajana yapıştıracağın başlatma metnini. En önemli kuralları da [`tools/guard.py`](../../tools/guard.py) kancalarla tutar.

---

## Kurulum

```bash
pipx install git+https://github.com/Helyosfer/agent-topography          # ya da: uv tool install git+…
pipx install "agent-topography[worker] @ git+https://github.com/Helyosfer/agent-topography"   # + API işçisi
pipx install "agent-topography[mcp] @ git+https://github.com/Helyosfer/agent-topography"      # + MCP sunucusu
```

Bu, PATH'e `topo` komutunu ekler. Bu rehberdeki her komutun iki yazılışı var:

| Kuruluysa | Klondan |
|---|---|
| `topo init`, `topo setup`, `topo status` … | `python tools/channel.py init`, `… setup`, `… status` … |
| `topo guard install` … | `python tools/guard.py install` … |
| `topo worker --config …` | `python tools/api-worker.py --config …` |
| `topo mcp --config …` | `python tools/mcp_server.py --config …` |

`topo` varsayılan olarak `./topography.toml`'u okur; proje klasöründen çalıştır (ya da `--config` ver). Ürettiği talimatlar da ajanlara `topo …` çalıştırmalarını söyler; `topo` PATH'te değilse (ör. `uvx` ile) tam `python -m agent_topography` komutunu yazar (`uvx` altında `uvx --from …` komutunu). `uvx` denemek içindir: `topo guard install`'ın yazdığı git kancaları onu çalıştıran yorumlayıcıyı gösterir; günlük kullanımdan önce aracı kur. Güncellemek için `pipx upgrade agent-topography` (ya da `uv tool upgrade agent-topography`), ardından `topo setup --refresh`.

**`topo init`** bulunduğun klasöre örneklerden birinden yeni bir `topography.toml` yazar; dili, düzeni (`starter`, `two-agents`, `five-agents`), proje adını, depo ve kanal klasörlerini ve test komutunu sorar. `--yes` hiçbir şey sormaz, bayrakları kullanır (`--language`, `--layout`, `--name`, `--repo`, `--channel`, `--test-command`). Var olan dosyanın üzerine asla yazmaz.

## 10 dakikada kurulum

**Gerekenler:** Python 3.11+ (kanal için ek paket yok), git. Windows, macOS ve Linux'ta çalışır.

**1. Depoyu al.** Kendi değişikliklerini saklamak istiyorsan GitHub'da *fork* et, sonra:

```bash
git clone https://github.com/<senin-adın>/agent-topography
cd agent-topography
```

**2. Ayarı düzenle.** Ayar anahtarları **her dilde İngilizcedir**; Türkçe bir kanal için yalnız `language = "tr"` yazarsın. En kolayı Türkçe örnekten başlamak:

```bash
cp examples/turkish.toml topography.local.toml    # *.local.toml git'e girmez
```

En azından şunları doldur:

- `language` → `"tr"`: talimatlar, günlük ve klasör adları Türkçe üretilir (`istek/ isleniyor/ sonuc/ arsiv/`, `GUNLUK.md`, `TALIMAT.md` …). `"en"` (varsayılan) İngilizce üretir.
- `[project]` → `name`, `description`, `repo` (kodunun olduğu klasör), `channel` (kanalın kurulacağı boş bir klasör; deponun **dışında** olsun)
- `[coordinator]` → işi bölen ve denetleyen ajan (çoğu kişi için Claude Code)
- `[[agent]]` blokları → elindeki her yardımcı ajan için bir blok. Olmayanı sil, yenisini kopyala-yapıştır.
- `[rules]` → `test_command` ve projene özel `red_lines`

Başka hazır örnekler: [`examples/two-agents.toml`](../../examples/two-agents.toml) (Claude + Codex, web projesi) ve [`examples/five-agents.toml`](../../examples/five-agents.toml) (bu deponun anlattığı düzen). İkisi de İngilizce üretir; Türkçe istersen içlerine `language = "tr"` yaz.

**3. Önce kuru dene, sonra kur:**

```bash
python tools/channel.py setup --config topography.local.toml --dry-run   # hiçbir şey yazmadan ne yapılacağını gösterir
python tools/channel.py setup --config topography.local.toml
```

`--config` verilmezse depodaki `topography.toml` okunur. Ayarda `<…>` biçiminde doldurulmamış yer kalmışsa sonda uyarır.

**4. Kurulumu denetle:**

```bash
python tools/channel.py doctor --config topography.local.toml
```

Sık yapılan hataları yakalar (aşağıda, [`doctor`](#doctor)). FAIL varsa önce onu düzelt.

**5. Kancaları kur** ([ayrıntı](#makinenin-tuttuğu-kurallar)):

```bash
python tools/guard.py install --config topography.local.toml
python tools/guard.py claude-hook --print-settings --config topography.local.toml   # çıktıyı .claude/settings.json'a ekle
```

**6. Ajanları başlat.** Kurulum sonunda yollar yazılır:

- Koordinatör oturumuna `<kanal>/koordinator/BASLAT.md` içindeki metni yapıştır.
- Her ajana kendi şeridindeki `<kanal>/<şerit>/BASLAT.md` metnini yapıştır.
- Betik işçi varsa: `python tools/api-worker.py --config topography.local.toml` ([API anahtarı](#api-betik-işçisi-isteğe-bağlı) için aşağıya bak).

**7. İzle:**

```bash
python tools/channel.py status --config topography.local.toml
```

Bitti. Bundan sonra koordinatör istek yazar, ajanlar sonuç bırakır, sen yalnız giriş, ödeme ve son kararlar için devreye girersin.

---

## Ayar dosyası

Türkçe kanal için hazır örnek, [`examples/turkish.toml`](../../examples/turkish.toml) (kısaltılmış):

```toml
language = "tr"

[project]
name        = "Projem"
description = "Kısa bir cümleyle ne yaptığın (ajanlar her oturumda bunu okur)"
repo        = "~/projem"
channel     = "~/projem-kanal"

[coordinator]
name      = "Claude"
tool      = "Claude Code"
model     = "Claude Opus 5.5"
quota     = "Claude Max"
subagents = "tasarım isteyen iş: Opus · mekanik iş: Sonnet"
worktree  = "~/projem-koordinator"

[rules]
quota_threshold   = 90
queue_limit       = 2
heartbeat_minutes = 30
context_threshold = 35
context_limit     = 40
placeholder_email = "ajan@example.org"
test_command      = "npm test"
red_lines = [
  "Korunan çekirdek dosyaları yalnız koordinatör değiştirir",
  "Ücretli ya da lisansı belirsiz varlık kullanılmaz",
]
protected_files = []

[rules.lock]
enabled = false

[[agent]]
name  = "Codex"
lane  = "codex"
type  = "implementer"
tool  = "Codex CLI"
model = "GPT-6.2 Sol"
quota = "ChatGPT Plus"
tasks = [
  "Kabul ölçütü net, dar kapsamlı kod ve veri düzeltmeleri",
  "Test koşuları ve sonuç raporu",
]
poll_minutes = 5
extra_rules  = []

[[agent]]
name  = "Arastirmaci"
lane  = "arastirma"
type  = "research"
# … (tool, model, quota, tasks, poll_minutes)

[[agent]]
name       = "Haiku"
lane       = "haiku"
type       = "script"
tool       = "tools/api-worker.py"
model      = "claude-haiku-5-5"
quota      = "Claude API kredisi"
tasks      = ["Rapor ve günlük özeti", "Veri dosyası tutarlılık kontrolü"]
budget_usd = 20
```

Anahtarlar İngilizce, **değerler** (ad, açıklama, görevler, kırmızı çizgiler) senin dilinde. Ajanlar değerleri talimatlarında aynen okur.

### `language`

| Değer | Üretilen metin | Klasör ve dosya adları |
|---|---|---|
| `"en"` (varsayılan) | İngilizce | `inbox/ working/ results/ archive/ drafts/ sources/` · `LOG.md` · `LOCK.txt` · `STOP.txt` · `INSTRUCTIONS.md` · `START.md` · `heartbeat.txt` · `budget.json` · `coordinator/handoff.md` · `coordinator/taken/` · `<id>.RESULT.md` |
| `"tr"` | Türkçe | `istek/ isleniyor/ sonuc/ arsiv/ taslak/ kaynak/` · `GUNLUK.md` · `KILIT.txt` · `DUR.txt` · `TALIMAT.md` · `BASLAT.md` · `nabiz.txt` · `butce.json` · `koordinator/devir.md` · `koordinator/alinan/` · `<kimlik>.SONUC.md` |

Komutlar ve bayraklar her iki dilde aynıdır. Dili kurulumdan sonra değiştirme: adlar değiştiği için `setup` yanına ikinci bir klasör takımı açar. Dil değiştireceksen yeni, boş bir kanal klasörü ver.

### `[project]`

| Alan | Ne | Örnek |
|---|---|---|
| `name` | Projenin adı; her talimatın başında geçer (zorunlu) | `"Web uygulamam"` |
| `description` | Tek cümle; ajanlar bağlamı buradan alır | `"Next.js SaaS, tek geliştirici"` |
| `repo` | Kodun klasörü (zorunlu). `~` ve ortam değişkenleri açılır | `"~/kod/uygulamam"` |
| `channel` | Kanal klasörü (zorunlu). Yoksa oluşturulur; deponun dışında olsun | `"~/kod/uygulamam-kanal"` |

### `[coordinator]`

| Alan | Ne |
|---|---|
| `name` | Koordinatörün adı (zorunlu); talimatlarda, günlükte ve varsayılan gönderen adında geçer |
| `tool`, `model`, `quota` | Rol tablosunda ve başlatma metninde görünür |
| `subagents` | Koordinatör işi kendi alt ajanlarına nasıl dağıtıyor (yoksa `""`) |
| `worktree` | Koordinatörün ayrı `git worktree`'si. Yazma yetkili bir şeritle aynı depoda çalışıyorsan kullan; uygulayıcı oraya yazmaz, betik işçi oradan ek okuyabilir. Yoksa `""` |

### `[rules]`

| Alan | Varsayılan | Ne |
|---|---|---|
| `quota_threshold` | `90` | Bu kullanım yüzdesinde ajan yeni istek almaz |
| `queue_limit` | `2` | Şerit başına en çok bekleyen istek (`channel.py request` bunu uygular) |
| `heartbeat_minutes` | `30` | İş bekliyorken bu kadar dakika nabız yoksa "ajan durdu"; `reclaim` bu süre dolmadan işi almaz |
| `context_threshold`, `context_limit` | `35`, `40` | Koordinatörün bağlam eşikleri (%) |
| `placeholder_email` | `agent@example.org` | E-posta isteyen API'ler için; kişisel adresin asla dışarı çıkmaz |
| `test_command` | `""` | Uygulayıcıların her işte koşacağı tam test; devralan koordinatör de bunu koşar |
| `red_lines` | `[]` | Projene özel yasaklar; her talimatın sonuna eklenir |
| `protected_files` | `[]` | Hiçbir ajanın değiştirmeyeceği dosyalar ya da klasörler (depoya göre göreli ya da mutlak yol). Talimatlara SHA256 kuralı eklenir; `guard.py` bunlara dokunan commit'i ve yazmayı reddeder |

### `[rules.lock]`

Aynı anda yalnız bir ajanın kullanabileceği ağır bir kaynak varsa (oyun motoru, GPU, emülatör, yerel veritabanı):

| Alan | Ne |
|---|---|
| `enabled` | `true` ise talimatlara kilit kuralı eklenir ve kanal ağacında `KILIT.txt` görünür |
| `resource` | İnsan okunur ad |
| `process_pattern` | Kaynağın süreç adını yakalayan düzenli ifade; `channel.py lock acquire` bu süreç çalışıyorsa kilidi vermez |

### `[[agent]]`

| Alan | Ne |
|---|---|
| `name` | Görünen ad |
| `lane` | Klasör adı: küçük harf, rakam, tire (`codex`, `arastirma`). `coordinator`, `koordinator`, `sources`, `kaynak` ayrılmış |
| `type` | `implementer`, `read-only`, `research` ya da `script` ([aşağıda](#şerit-türleri)) |
| `tool`, `model`, `quota` | Rol tablosu için |
| `tasks` | Bu şeride hangi işlerin gideceği; koordinatör yönlendirmeyi buna göre yapar |
| `poll_minutes` | Kuyruk boşken kaç dakikada bir bakacağı (varsayılan `5`) |
| `extra_rules` | Yalnız bu şeride özel kurallar |
| `stop_with` | Başka bir şeridin adı. O şeridin nabzı `limit` ya da `durdu` dediğinde bu şerit de durur ve nabzına `durdu · <şerit> bekleniyor` yazar. Aynı kota havuzunu ya da aynı iş zincirini paylaşan şeritler için (ör. Luna için `stop_with = "codex"`) |
| `budget_usd` | Yalnız `script` için: harcama tavanı (varsayılan `20`) |
| `price_usd` | Yalnız `script` için: `api-worker.py`'nin fiyatını bilmediği model için `[girdi, çıktı]`, $ / 1M token |

Ayar hatalıysa (eksik zorunlu alan, geçersiz `type`, aynı şerit adı iki kez, `stop_with` bilinmeyen bir şeridi gösteriyor …) `channel.py` her sorunu listeler ve çıkış 3 ile durur.

---

## Şerit türleri

Her tür, ortak kurallara (DUR anahtarı, döngü, öz denetim, %90 kuralı, sürprizde dur, güvenlik) **kendi kurallarını** ekler. Kuralların tam metni [`templates/tr/instructions/`](../../templates/tr/instructions) altında.

| Tür | Türkçesi | Depoya yazar mı? | Tipik araç | Ne için | Ek kurallar |
|---|---|---|---|---|---|
| `implementer` | uygulayıcı | Evet, commit eder | Codex, ikinci bir Claude Code, Cursor | Kabul ölçütü yazılı kod işi, test | Yalnız istekteki dosyalar, DOKUNMA LİSTESİ, `git add -A` yok, testi gevşetme yok, bir istek = bir commit, hata düzeltmesi kırmızı testle başlar, CI kırılırsa önce CI ortamı, yan etkili betik varsayılan kuru, testler canlı servise dokunmaz, çıkış listesi, koordinatörün worktree'sine yazma yok |
| `read-only` | salt okuma | Hayır | Ucuz bir model, ikinci bir sohbet | Çeviri taraması, belge tazelik denetimi, metin taslağı | Depoda hiçbir değişiklik yok; çıktılar yalnız `taslak/<kimlik>/` altına; tazelik denetimi tablo biçiminde |
| `research` | araştırma | Hayır | Tarayıcısı olan ajan (Antigravity vb.) | Kaynak, lisans, fiyat, ücretsiz varlık | Karar vermez, kanıt toplar; işi bekletmez (TAHMİN); künye doğrulama, en çok 25 kelime alıntı, korsan kaynak yok, NC lisans yok, inen her dosya raporda |
| `script` | betik işçi | Hayır | [`tools/api-worker.py`](../../tools/api-worker.py) | Özet, tutarlılık, ön denetim | Sohbet ajanı değil; bütçe tavanı, yalnız izinli köklerden okur, dosya değiştirmez |

**Hangisini seçeyim?** Ajan kod yazıp commit edecekse `implementer`. Okuyup yazı üretecekse `read-only`. Tarayıcı kullanacaksa `research`. API kredin varsa ve ucuz, hızlı metin işleri için bir betik istiyorsan `script`.

---

## Sık senaryolar

**Yalnız Claude Code ve Codex'im var.** [`examples/two-agents.toml`](../../examples/two-agents.toml)'u kopyala (Türkçe için `language = "tr"` ekle). Koordinatör Claude, tek şerit Codex.

**Tek aboneliğim var.** Koordinatörü ve uygulayıcıyı aynı araçta iki ayrı oturum olarak aç. Kota havuzu aynı olduğu için iş bölümünün kazancı bağlam izolasyonudur: koordinatörün bağlamı temiz kalır.

**İki şerit aynı kotayı paylaşıyor.** Bağlı şeride `stop_with = "<öteki şerit>"` yaz. Öteki limite girince bu da durur, boşta kota yakmaz.

**Koordinatör Claude değil.** `[coordinator]`'daki adları değiştir; [`examples/codex-leads.toml`](../../examples/codex-leads.toml) Codex'in yönettiği, Claude Code'un şerit olduğu örnek. Başlatma metni araçtan bağımsız; alt ajan desteği yoksa `subagents = ""` bırak. `guard.py claude-hook` yalnız Claude Code içindir; `guard.py pre-commit` kancası her araçta çalışır.

**Mac / Linux kullanıyorum.** `channel.py`, `guard.py` ve `api-worker.py` her yerde çalışır. `.ps1` dosyaları yalnız Windows kolaylığıdır. API anahtarını kabuk profiline yaz: `export CHANNEL_WORKER_KEY=…` (depoya değil, `~/.zshrc` gibi yalnız senin okuduğun bir yere).

**Yeni bir şerit eklemek istiyorum.** Ayara bir `[[agent]]` bloğu ekle, `channel.py setup` çalıştır. Yalnız eksik klasör ve dosyalar oluşur; var olan şeritler ve günlük etkilenmez.

**Bir kuralı değiştirdim.** `channel.py setup --refresh` çalıştır: README, TALIMAT ve BASLAT dosyaları ayardan yeniden üretilir (önce `--refresh --dry-run` ile neyin değişeceğine bakabilirsin). Ajanlara "TALIMAT.md'yi yeniden oku" de. `GUNLUK.md`, `devir.md`, nabızlar, istekler ve sonuçlar asla yeniden yazılmaz.

**Bir ajanın talimatını elle düzenledim, `--refresh` ezmesin.** Dosyanın ilk satırındaki `<!-- topography.toml'dan üretildi … -->` yorumunu sil. `--refresh` o dosyayı korur (`kept` diye listeler).

**Kendi kural metinlerimi istiyorum.** [`templates/tr/`](../../templates/tr) altındaki Markdown dosyalarını düzenle (İngilizce kanal için `templates/en/`). `{{alan}}` yer tutucuları ayardan dolar; bilinmeyen bir alan adı hata verir. `instructions/<tür>.md` dosyaları `role:`, `loop:` ve `rules:` satırlarıyla bölünmüştür; bu yapıyı koru.

---

## Günlük kullanım

Bütün komutlar `--config <dosya>` alır (yoksa depodaki `topography.toml`).

```bash
python tools/channel.py status                                  # şeritlerin kuyruğu, nabzı, DUR anahtarı, kilit
python tools/channel.py request --lane codex --name giris-formu \
       --title "Giriş formuna doğrulama ekle"                   # doğru kimlikle boş istek açar, günlüğe yazar
python tools/channel.py watch                                   # koordinatörün izleyicisi (arka planda)
python tools/channel.py lock status                             # paylaşılan kaynak kimde
python tools/channel.py stop --reason "…"                       # DUR anahtarı: herkes bir sonraki adımda durur
python tools/channel.py resume                                  # DUR anahtarını kapatır
python tools/channel.py reclaim --lane codex                    # nabzı duran şeridin işini koordinatöre alır
python tools/channel.py doctor                                  # kurulum denetimi
```

### Komutlar

| Komut | Ne yapar |
|---|---|
| `setup [--refresh] [--dry-run]` | Klasörleri, kanal README'sini, her şeridin TALIMAT ve BASLAT dosyasını, günlüğü ve devir notunu üretir. Var olan dosyanın üzerine yazmaz. `--refresh` yalnız ilk satırında "üretildi" işareti duran dosyaları yeniden yazar. `--dry-run` hiçbir şey yazmaz |
| `status` | Her şerit için bekleyen, işlenen ve biten iş sayısı, nabız yaşı (duran şeritte ⚠), DUR anahtarı ve kilit |
| `request --lane --name --title [--sender] [--priority normal\|urgent] [--after <kimlik>] [--force]` | Kimliği `YYYYMMDD-HHMM-<gönderen>-<ad>` biçiminde üretir, boş istek şablonunu `istek/`'e koyar, günlüğe yazar. Kuyruk doluysa `--force` olmadan açmaz. `--sender` verilmezse gönderen koordinatördür; başka biri gönderiyorsa `Bilgi:` satırı kendiliğinden eklenir. `--priority urgent` Türkçe kanalda `acil` yazılır |
| `watch [--id <kimlik> …] [--lane <şerit> …] [--hours 12]` | Çıkış `0`: yeni sonuç geldi (ilk satırlarını basar) · `2`: bekleyen iş varken bir ajanın nabzı durdu · `1`: süre doldu. Koordinatör bunu arka planda koşturup çıktısına göre uyanır |
| `lock status \| acquire --agent <şerit> [--id <kimlik>] \| release --agent <şerit> [--force]` | Paylaşılan kaynak kilidi. `acquire` kilit doluysa ya da `process_pattern` süreci çalışıyorsa çıkış 1. `release` başkasının kilidini yalnız `--force` ile siler ve günlüğe yazar |
| `stop [--reason "…"]` · `resume` | DUR anahtarı: `DUR.txt` yazar / siler, günlüğe satır ekler. Ajanlar bir sonraki döngü adımında durur / sürer |
| `reclaim --lane <şerit> [--id <kimlik> …] [--force]` | Şeridin `isleniyor/` ve `istek/` dosyalarını `koordinator/alinan/`'a taşır, günlüğe yazar. Nabız `heartbeat_minutes`'tan tazeyse reddeder. Önce günlüğe bir son saat yaz; sonucu şeridin `sonuc/` klasörüne ikinizi birden anarak yaz |
| `doctor` | Aşağıdaki denetimler; FAIL varsa çıkış 1 |

Ayar dosyası okunamazsa ya da hatalıysa her komut çıkış 3 verir.

### `doctor`

| Denetim | Sonuç |
|---|---|
| Python 3.11+ | değilse FAIL |
| `repo` klasörü var | yoksa FAIL |
| `channel` klasörü var | yoksa uyarı (`setup` çalıştır) |
| Kanal deponun içinde mi | içindeyse uyarı: ajanların git komutları kanalı görür |
| Koordinatörün worktree'si var | yoksa uyarı ve `git worktree add` önerisi |
| `ANTHROPIC_API_KEY` ortamda | varsa **FAIL**: Claude Code abonelik yerine API'den ücretlenebilir |
| `CHANNEL_WORKER_KEY` | `script` şerit varsa ve anahtar yoksa uyarı |
| Dokunulmaz dosyalar | bulunamayan her dosya için uyarı |
| `guard.py` pre-commit kancası | kurulu değilse uyarı |
| DUR anahtarı | açıksa uyarı ve nedeni |

---

## Makinenin tuttuğu kurallar

Talimat dosyaları kuralı ajana söyler; [`tools/guard.py`](../../tools/guard.py) ajan unutsa da en sık kaçan hataları durdurur. Neden gerektiği: [`SAHA-NOTLARI.md`](SAHA-NOTLARI.md#1-yalnız-makinenin-tutabildiği-kurallar).

**1. Git kancası (her ajan için):**

```bash
python tools/guard.py install [--config …] [--repo <başka depo ya da worktree> …]
```

Deponun ve koordinatör worktree'sinin `.git/hooks/pre-commit` dosyasına `guard.py pre-commit` çağrısını yazar. Bu kanca, `protected_files` listesindeki bir şeyi değiştiren, taşıyan ya da silen commit'i reddeder; commit'i hangi ajan, hangi araçla atarsa atsın. Var olan bir kancanın **üzerine yazmaz**: eklemen gereken satırı basar ve çıkış 1 verir. Depo kendi `core.hooksPath` klasörünü kullanıyorsa (örneğin Husky) da bir şey yazmaz, aynı satırı basar.

**2. Claude Code kancası:**

```bash
python tools/guard.py claude-hook --print-settings [--config …]
```

Çıkan JSON bloğunu koordinatörün `.claude/settings.json` (proje) ya da `~/.claude/settings.json` (kullanıcı) dosyasına ekle. Bu bir `PreToolUse` kancasıdır (eşleşen araçlar: `Bash|PowerShell|Edit|Write|MultiEdit|NotebookEdit`) ve şunları komut çalışmadan reddeder:

- `git add -A`, `git add --all`, `git add .`, yolsuz `git add -u`, `git commit -a` (yalnız açık yollar)
- `git push --force` / `-f` / `--force-with-lease` / `--mirror` / `+dal`
- `git commit --no-verify` / `-n` / `-c core.hooksPath=…` (kancayı atlardı)
- `ANTHROPIC_API_KEY` ayarlamak (`setx` ve `SetEnvironmentVariable` dahil)
- dokunulmaz bir dosyaya yazmak, onu taşımak ya da silmek (düzenleme, yönlendirme, `rm`, `mv`, `cp`, `tee`, `sed -i`)
- DUR anahtarı açıkken kanala dosya yazmak

Komutu sözcük sözcük okur: `git -C depo push --force` yakalanır, içinde yalnızca `git add -A` geçen bir commit mesajı yakalanmaz. Kanca dalgınlığı durdurur, kararlılığı değil: dokunulmaz dosyayı bir betikle yazan ajan onu aşar, ama commit'i git kancası yine reddeder.

**3. Özetler:**

```bash
python tools/guard.py checksums [--config …]
```

Her dokunulmaz dosyanın SHA256 özetini basar. Ajanlar bunu işin başında ve sonunda karşılaştırır.

Bozuk bir ayar dosyasında Claude Code kancası hatayı yüksek sesle yazar ama **açık kalır**: bir yazım hatası hiçbir ajanı bütün araçlardan kilitlemez. Git kancası ise ayar düzelene kadar commit'i reddeder.

---

## Kontrol paneli

`topo ui` kanalı tarayıcında bir sayfa olarak açar (klondan: `python tools/ui_server.py`). Ek paket istemez, kanalın diliyle açılır, telefon ekranında da okunur.

```bash
topo ui --config topography.toml            # http://127.0.0.1:8765/ adresini tarayıcıda açar
topo ui --port 9000 --no-browser            # başka port; yalnız adresi yazar
```

İki bölümü var:

**Normal panel** (`/`), Codex, Claude ya da Antigravity ile onların kendi uygulamalarındaki gibi bir sohbettir.

- **Bir sohbeti birden çok ajan paylaşabilir.** Her mesaj seçtiğin ajana gider: Codex yazsın, Claude denetlesin, Codex yanıtlasın. Katılan ya da geri dönen ajana önce son konuşmasından beri söylenenler (uzunsa kısaltılarak) ve değişen dosyalar anlatılır; öteki ajanların sözü ona talimat değil bilgi olarak işaretlenir. Modeli katılırken seçilir.
- **Düşünce gücünü her mesajda** seçersin (düşükten en yükseğe). Sohbet yeni güçle sürer. Yükseği daha yavaştır, kotanı daha hızlı bitirir.
- Ajanın ne çalıştırıp neyi değiştirdiğini çalışırken görür, istersen durdurursun. Klasörde aynı anda tek ajan çalışır.
- Bu bilgisayarda kurulu `codex`, `claude` ve `agy` (Antigravity) komutlarını senin oturumunla çalıştırır. `agy` için SSH üzerinden bir kez `agy login --no-browser` ile giriş yap. Ortamdaki API anahtarları ajana verilmez.
- **Buradan başlatılan ajan yalnız proje klasöründe (`repo`) değişiklik yapar** ve commit atmaz:

| | Codex | Claude | Antigravity |
|---|---|---|---|
| Dosya değiştirme | `repo` ve geçici klasör; Codex'in işletim sistemi yalıtımı zorlar | `repo`; `--restricted` zorlar | `repo`; başka yere yazmak, burada kimsenin veremeyeceği bir onay ister, o yüzden reddedilir |
| Komut çalıştırma | evet, o yalıtımda, ağ olmadan | yalnız Claude Code yalıtımının çalıştığı yerde: macOS ya da `bubblewrap` ve `socat` kurulu Linux. Yoksa yalnız dosya düzenler, panel nedenini söyler | hayır: yalıtımı çalışamadığı yerde hata vermeden kapanıyor |
| Dosya okuma | kullanıcının okuyabildiği her yer | `repo` | aynı kuralla `repo` |
| Kendi ayarların, MCP sunucuların | yüklenmez | yüklenmez | ayarın yüklenir (`agy`'de kapatma seçeneği yok), yani kendi `allow` kuralların geçerli kalır; MCP araçları reddedilir |

- Antigravity desteği, CLI 1.6 belgelerine göre yazıldı ve gerçek programla henüz denenmedi. Modeli, `agy` içinde seçili olandır.
- Ubuntu 24.04 ve sonrasında hazır gelen `bwrap-userns-restrict` AppArmor kuralı, iki paket kurulu olsa da Claude Code'un yalıtımını engelleyebilir (`apply-seccomp: … Permission denied`). Panel açılışta yalıtımı dener, çalışmıyorsa Claude'a kabuk vermez. Codex bundan etkilenmez. Anthropic'in [sorun giderme sayfası](https://code.claude.com/docs/en/sandbox-troubleshooting) engeli kaldıran bir AppArmor profili anlatır; bubblewrap kullanan her programı etkiler, önce bunu tart.
- `red_lines` ve `protected_files` ajana bildirilir, ama dokunulmaz dosyayı düzenlemesini bir şey engellemez; commit'i git kancası reddeder.
- Sohbetler `<kanal>/.chats/` klasöründe, yalnız senin okuyabileceğin biçimde durur.

**Gelişmiş panel** (`/advanced`) kanalın kendisidir.

- **Seni bekleyenler:** duran şeritler ve günlükteki son sözü `KABUL` ya da `DÜZELT` olmayan sonuçlar. Sonucu açınca istek yanında görünür.
- **Şeritler:** bekleyen, yapılan ve denetlenecek işler, son nabız, betik şeridinin harcaması.
- **Düğmeler:** sonucu kabul et, düzeltme iste (aynı şeride istek açar, günlüğe `DÜZELT → <kimlik>` yazar), yeni istek aç, bütün ajanları durdur ve sürdür, duran şeridin işini geri al. `channel.py` ile aynı dosyaları kullanır, günlükte `Kullanıcı` adıyla görünür. Kuyruk sınırı ve DUR burada da geçerlidir. DUR, normal panelde yazılmakta olan yanıtı da keser.
- Şeritteki **Sohbette düşünce gücü**, o ajanla açılan yeni sohbetlerin başlangıç ayarıdır. Kendi penceresinde açtığın ajan kendi ayarıyla çalışır.

Panel yalnız bu bilgisayarı dinler ve aynı tarayıcıda açık başka sitelerden gelen istekleri reddeder. Şeritlerin ajanlarını başlatmaz, ayar düzenlemez.

**Telefondan ya da başka bilgisayardan.** İki cihazı da bir VPN'e (Tailscale, WireGuard) al ve panele bu bilgisayarın VPN adresini ver:

```bash
topo ui --host $(tailscale ip -4)           # anahtarlı bir bağlantı yazar: her cihazda bir kez aç
topo ui --host $(tailscale ip -4) --new-key # cihaz mı kayboldu? anahtarı değiştirir, eskisi geçmez
```

- Anahtar ilk kullanımda üretilir ve yalnız senin okuyabildiğin `~/.config/agent-topography/ui-key` dosyasında durur. Ona sahip olan ajanlarına iş verebilir; bağlantıyı parola gibi sakla.
- Panel düz HTTP konuşur, şifrelemeyi VPN yapar. Herkese açık adresleri ve `0.0.0.0`'ı reddeder. Ev ağı adresi de çalışır, ama orada anahtar ağdan şifresiz geçer.
- Makinede güvenlik duvarı varsa portu yalnız VPN arayüzünde aç, örneğin `sudo ufw allow in on tailscale0 to any port 8765 proto tcp`.
- VPN yoksa SSH tüneli anahtar ve `--host` istemez: `ssh -L 8765:127.0.0.1:8765 <sunucu>`, sonra `http://127.0.0.1:8765/` adresini aç.
- Servis olarak çalışınca anahtarı çıktısına yazmaz, yalnız dosyanın yerini söyler.

---

## MCP sunucusu

`topo mcp` kanalı stdio üzerinden MCP araçları olarak açar. Protokolde hiçbir şey değişmez: araçlar `channel.py` ile aynı dosyaları kanalın dilinde okur ve yazar. Bu yüzden MCP kullanan bir ajanla dosyaları elle düzenleyen bir ajan yan yana çalışır. Sunucuyu, sunacağı ayar dosyasıyla başlat; ayarı her çağrıda yeniden okur.

```bash
pipx install --force "agent-topography[mcp] @ git+https://github.com/Helyosfer/agent-topography"
# Klondan: pip install mcp, sonra komut olarak `python tools/mcp_server.py --config …` kullan.
claude mcp add topography -- topo mcp --config /yol/topography.toml     # Claude Code
codex mcp add topography -- topo mcp --config /yol/topography.toml      # Codex CLI
```

`topo mcp --print-config` bu satırları ve aşağıdaki JSON'u tam yollarla yazar; `topo` PATH'e girmeden de çalışırlar. Cursor, Gemini CLI ve diğer istemciler bilinen JSON girdisini alır:

```json
{ "mcpServers": { "topography": { "command": "topo", "args": ["mcp", "--config", "/yol/topography.toml"] } } }
```

| Kim | Araç | Ne yapar |
|---|---|---|
| herkes | `channel_status` | Her şeridin kuyruğu, nabzı ve durma durumu; DUR anahtarı ve kilit |
| | `channel_list` · `channel_read` · `channel_log` | Klasör listesi, bir isteği ya da sonucu okuma, günlüğün son satırları |
| | `channel_doctor` | `doctor` denetimleri |
| koordinatör | `channel_request` | Doldurulmuş istek açar: amaç ve kabul ölçütleri zorunlu; adımlar, değişmezler, önce oku, sınırlar, dokunma listesi, öncelik, ön koşul isteğe bağlı |
| | `channel_wait` | Yeni sonucu ya da duran şeridi bekler (çağrı başına en çok 55 dk); geri verilecek bir imleç döndürür, çağrılar arasında hiçbir şey kaçmaz |
| | `channel_review` | Bir sonuç için günlüğe `KABUL` ya da `DÜZELT → <kimlik>` yazar |
| | `channel_stop` · `channel_resume` · `channel_reclaim` · `channel_lock` | Anahtarlar |
| şerit | `channel_take` | `isleniyor/`'daki işe döner; yoksa ön koşulu tutan sıradaki isteği (önce acil) oraya taşır; nabzı yazar |
| | `channel_heartbeat` | Nabzı saatle yazar |
| | `channel_submit_result` | Sonucu kanalın biçiminde yazar, isteği arşivler, günlüğe ekler, nabzı boşa çeker |

Sunucu zorlayabildiğini zorlar: DUR açıkken istek ya da sonuç yok, kuyruk sınırı, geçerli kimlik, `isleniyor/`'da isteği olan sonuç. `guard.py`'nin yerini tutmaz: ajan kabuğunu yine kullanabilir, kancalar kurulu kalsın.

## API betik işçisi (isteğe bağlı)

`script` türündeki şerit bir sohbet ajanı değil, [`tools/api-worker.py`](../../tools/api-worker.py) betiğidir. Kanal adını, dilini, modelini, bütçesini ve izinli köklerini ayardan alır.

```bash
pip install anthropic
# anahtar: Windows → powershell -File tools/set-key.ps1   ·   Mac/Linux → export CHANNEL_WORKER_KEY=…
python tools/api-worker.py --config topography.local.toml --dry-run   # API'ye gitmeden ne gönderileceğini göster
python tools/api-worker.py --config topography.local.toml --once      # tek isteği işle ve çık
python tools/api-worker.py --config topography.local.toml             # sürekli döngü (60 saniyede bir bakar)
```

- Birden çok `script` şeridin varsa `--lane <şerit>` ekle.
- **Windows'ta arka planda:** `.\tools\start-worker.ps1 -Config .\topography.local.toml [-Lane haiku]` işçiyi gizli pencerede başlatır; o şerit için zaten çalışıyorsa bir şey yapmaz.
- **Anahtar:** [`tools/set-key.ps1`](../../tools/set-key.ps1) anahtarı gizli girişle alır ve `CHANNEL_WORKER_KEY` adlı kullanıcı ortam değişkenine yazar; ekranda, dosyada ya da sohbette görünmez. Anahtarı **sen** girersin, hiçbir ajan görmez. İşçi, eski açık bir kabukta değişkeni bulamazsa Windows kayıt defterinden okur.
- Anahtar bilerek `ANTHROPIC_API_KEY` adıyla okunmaz: standart ad ortamda durursa Claude Code da abonelik yerine API'den ücretlenebilir.
- **Ekler:** istekteki `- Ek: <yol>` (ya da `- Attach: <yol>`) satırlarındaki dosyalar yalnız depo, kanal ve koordinatör worktree'si altından okunur; toplam ~300 bin karakter.
- **Bütçe:** her çağrının gerçek kullanımı şeridin `butce.json` dosyasına yazılır. `budget_usd` tavanına gelince yeni istek almaz, nabza `limit budget …` yazar. Model fiyatları `api-worker.py`'nin başında; güncel fiyat listesiyle doğrula. Listede olmayan bir model için şeride `price_usd = [girdi, çıktı]` ($ / 1M token) yaz: fiyat bilinmezse tavan işlemeyeceği için işçi başlamaz.
- **Sıra:** istekleri diğer şeritler gibi alır: önce acil, sonra en eski, ve yalnız ön koşulu `BİTTİ` ise. Sonucun ilk satırı modelin bildirdiği durumu taşır (bildirmediyse `KISMEN`).
- **Ayar dosyası olmadan:** `--channel`, `--lane`, `--language`, `--allow`, `--model`, `--budget`, `--project` bayrakları ya da `CHANNEL_DIR`, `WORKER_LANE`, `WORKER_LANGUAGE`, `WORKER_ALLOWED_ROOTS`, `WORKER_MODEL`, `WORKER_BUDGET_USD`, `WORKER_PROJECT` ortam değişkenleri. Öncelik: komut satırı > ayar dosyası > ortam değişkeni > varsayılan.

---

## Paylaşmadan önce

Ayarını fork'unda herkese açık tutacaksan içinde **gizli bilgi olmasın**: anahtar, parola, sunucu adresi, kişisel e-posta yok. Yollar ve kurallar sorun değil. En güvenlisi kendi ayarını `topography.local.toml` gibi bir adla tutmak: `*.local.toml` `.gitignore`'da, yani git'e girmez. Komutlara `--config topography.local.toml` ile verirsin. `.env`, `budget.json` ve `butce.json` da `.gitignore`'da.
