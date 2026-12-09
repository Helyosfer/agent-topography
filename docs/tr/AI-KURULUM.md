# AI kurulum talimatı

> **Bu dosya bir yapay zekâ ajanı için yazıldı.** Yeni bir bilgisayarı [`TOPOGRAFI.md`](TOPOGRAFI.md)'de anlatılan çalışma düzenine hazırlamak için neyi, hangi sırayla kuracağını buradan okursun. Kullanıcı sana bu depoyu ya da bu dosyanın adını verdiyse aşağıdaki sırayı izle.

## Kurallar (önce bunlar)

1. **Önce tespit et, sonra kur.** Her bileşen için önce var mı diye bak; varsa atla. Mevcut ayarların **üzerine yazma**, birleştir.
2. **Gizli bilgi bu depoda yok ve olmayacak.** Şifre, token, API anahtarı, SSH anahtarı, sunucu adresi gerekirse kullanıcıdan iste; dosyaya yazma, commit etme.
3. **Giriş ve ödeme kullanıcıda.** Hesap oturumlarını kullanıcı açar. Şifre ya da doğrulama kodu girme, satın alma yapma. Giriş gereken yerde dur ve kullanıcıdan iste.
4. **Yalnız bu listedekileri kur.** Listede olmayan bir şeyi "faydalı olur" diye ekleme.
5. **Doğrula.** Her adımın sonunda kurulumun çalıştığını bir komutla göster (sürüm, liste, bağlantı). Doğrulayamadığını "kuruldu" diye bildirme.
6. **Paket kimliklerini doğrula.** Aşağıdaki `winget` ve `npm` kimlikleri değişmiş olabilir; önce `winget search` / `npm view` ile doğrula, sonra kur.
7. **Raporla.** Sonda ne kurulduğunu, ne atlandığını (zaten vardı) ve neyin kullanıcıda kaldığını üç bölümle yaz.

## Sıra

### 1. Ön koşullar (Windows 11)

| Bileşen | Neden | Kontrol | Kurulum (doğrula) |
|---|---|---|---|
| Git | Her repo | `git --version` | `winget install Git.Git` |
| GitHub CLI | Repo, CI | `gh --version` | `winget install GitHub.cli`, sonra `gh auth login` (kullanıcı) |
| Python 3.12 (en az 3.11) | `tools/channel.py`, `tools/guard.py`, betik işçi | `py -3.12 --version` | `winget install Python.Python.3.12` |
| Node.js LTS | MCP sunucuları (`npx`), Codex CLI | `node --version` | `winget install OpenJS.NodeJS.LTS` |
| uv | Python araçları (graphify) | `uv --version` | `winget install astral-sh.uv` |

**Yalnız kullanıcının projesi gerektiriyorsa** (kullanıcıya sor):

| Bileşen | Neden | Kurulum |
|---|---|---|
| Git LFS | Büyük ikili varlıklar | `winget install GitHub.GitLFS`, sonra `git lfs install` |
| Visual Studio 2022 + "C++ ile masaüstü" | C++ derlemesi | `winget install Microsoft.VisualStudio.2022.Community`, iş yükünü ekle |
| Epic Games Launcher → Unreal Engine 5.x | Oyun motoru projeleri | Launcher'ı kur; motoru **kullanıcı** girişiyle indirir |
| Blender | Varlık üretimi | `winget install BlenderFoundation.Blender` |

### 2. Yapay zekâ araçları

| Araç | Rolü (bkz. `TOPOGRAFI.md` §3) | Kurulum |
|---|---|---|
| **Claude Code** | Baş mühendis ve denetçi | Anthropic'in resmî kurulum yönergesine göre; giriş kullanıcıda |
| **Codex** | Uygulayıcı; Luna şeridi | `npm install -g @openai/codex` (paket adını doğrula); giriş kullanıcıda |
| **Antigravity** | Tarayıcı araştırma şeridi | Google'ın resmî indirme sayfasından; giriş kullanıcıda |
| **Anthropic Python SDK** | Haiku betik işçisi (isteğe bağlı) | `py -3.12 -m pip install anthropic` |

### 3. Claude Code ayarları

1. [`manifest/claude-plugins.json`](../../manifest/claude-plugins.json) içindeki **marketplace**'leri ekle, sonra **eklentileri** etkinleştir. Mevcut `~/.claude/settings.json`'ı oku ve yalnız eksik anahtarları ekle (`enabledPlugins`, `extraKnownMarketplaces`); başka hiçbir ayarı değiştirme.
2. Kurulumdan sonra eklenti listesini göster (`claude plugin list` ya da eşdeğeri).

### 4. MCP sunucuları

- **Proje MCP'leri:** projenin kendi `.mcp.json` dosyası varsa onu kullan. Örnek: [`manifest/mcp.json`](../../manifest/mcp.json) (Unreal MCP ve Hugging Face). Yalnız kullanıcının projesi gerektiriyorsa projeye kopyala.
- **Unreal MCP** yalnız Unreal Editor **açıkken** çalışır; ilk denemeyi kullanıcıyla birlikte yap.
- **Kullanıcı düzeyi MCP'ler:** [`manifest/mcp-user.md`](../../manifest/mcp-user.md). Çoğu hesap girişi ister; her biri için Claude uygulamasındaki bağlayıcı ekranını kullanıcıya göster, girişi kullanıcı yapar.

### 5. Skill'ler

[`manifest/skills.md`](../../manifest/skills.md)'ye bak. Kaynağını bilmediğin bir skill'i **tahminle kurma**, kullanıcıya sor.

### 6. KANAL

[`OZELLESTIR.md`](OZELLESTIR.md)'yi oku. Kullanıcıyla birlikte [`topography.toml`](../../topography.toml)'u doldur (ya da kendi kopyasını `topography.local.toml` adıyla tut; `*.local.toml` git'e girmez):

- `language`: kullanıcı kanalın Türkçe olmasını istiyorsa `"tr"` (talimatlar, günlük ve klasör adları Türkçe üretilir); yoksa `"en"`. Ayar anahtarları her iki dilde de İngilizcedir. Türkçe hazır örnek: [`examples/turkish.toml`](../../examples/turkish.toml).
- Proje ve kanal klasörü (kanal deponun **dışında** olsun), elindeki ajanlar ve türleri (`implementer`, `read-only`, `research`, `script`), aynı kotayı paylaşan şeritler için `stop_with`, test komutu, projeye özel kırmızı çizgiler, dokunulmaz dosyalar.

Bilmediğin alanı tahminle doldurma, sor. Sonra sırayla (ayar dosyası farklıysa her komuta `--config <dosya>` ekle):

```
python tools/channel.py setup --dry-run
python tools/channel.py setup
python tools/channel.py doctor
python tools/guard.py install
```

- `setup --dry-run` hiçbir şey yazmadan neyin oluşacağını gösterir; çıktıyı kullanıcıya göster, sonra `setup`.
- `doctor` FAIL verirse düzeltmeden ilerleme. `ANTHROPIC_API_KEY` ortamda tanımlıysa bunu kullanıcıya söyle; değişkeni kaldırmak kullanıcının kararıdır.
- `guard.py install` var olan bir pre-commit kancasının üzerine yazmaz; eklenmesi gereken satırı basarsa kullanıcıya göster, birleştirmeyi onunla yap.
- Claude Code kancası için `python tools/guard.py claude-hook --print-settings` çıktısını kullanıcıya göster; `settings.json`'a eklemeden önce onay al ve mevcut ayarlarla birleştir.

Kurulumun sonunda yazılan `BASLAT.md` yollarını kullanıcıya ver; her ajana o metni kullanıcı yapıştırır. API betik işçisi kullanılacaksa anahtarı **kullanıcı** girer (Windows: `tools\set-key.ps1`, Mac/Linux: kabuk profilinde `export CHANNEL_WORKER_KEY=…`); sen anahtarı görmezsin.

### 7. Son kontrol

Kullanıcıya şu tabloyu ver (her satır için "var / kuruldu / kullanıcıda / atlandı"):

| Başlık | Durum |
|---|---|
| Ön koşullar | |
| Claude Code + eklentiler | |
| Codex | |
| Antigravity | |
| MCP'ler | |
| Skill'ler | |
| KANAL | |

Kullanıcıda kalan her iş için tek satır yaz: ne, nerede, neden sen yapamıyorsun.
