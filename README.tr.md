# Ajan Topografisi

**Yapay zekâ kod ajanlarından oluşan bir ekip için dosya tabanlı bir çalışma düzeni.** Bir koordinatör, her ajana bir şerit, tek bir ayar dosyası. Claude Code, Codex, bir tarayıcı ajanı ve bir API betiği, farklı şirketlerden olsalar da birbirinden habersiz aynı düzende çalışır.

[English](README.md) · **[Kendi düzenini kur](docs/tr/OZELLESTIR.md)** · [Topografi](docs/tr/TOPOGRAFI.md) · [Kanal protokolü](docs/tr/KANAL-PROTOKOLU.md) · [Saha notları](docs/tr/SAHA-NOTLARI.md) · [Araçlar](tools)

---

Büyük bir projeyi tek başına tek modelle yürütünce iki duvara çarpılıyor: **bağlam kirleniyor** ve **en pahalı modelin kotası hafif işlerde eriyor.** Bu depo sorunu "daha iyi bir model" yerine **iş bölümüyle** çözen gerçek bir düzeni anlatıyor ve kopyalanabilir kılıyor: ajanlarını [`topography.toml`](topography.toml) dosyasına yaz, tek komut çalıştır, her ajana bir başlatma metni yapıştır.

Bir Unreal Engine 5 / C++ oyunundaki aylarca süren gerçek oturumlardan doğdu, sonra başka projelerle (web uygulamaları, botlar, bir video hattı) sınandı. Buradaki her kural, o kural yokken bir şey ters gittiği için var: bkz. [saha notları](docs/tr/SAHA-NOTLARI.md).

![Gerçek bir oturum: kanal kurulumu, istek açma, izleyicinin Codex'in sonucunu yakalaması, guard.py'nin git add -A'yı reddetmesi, ardından aynı döngünün MCP araç çağrılarıyla yapılması](docs/assets/demo.svg)

<sub>Araçların geçici bir kanalda gerçek çalışması. İlk yarıda yalnız ajanın kendi işi canlandırıldı; MCP yarısı <code>topo mcp</code>'ye yapılan gerçek araç çağrıları ve gerçek yanıtlardan seçilmiş alanlar. Yeniden üretmek için: <code>python docs/assets/make-demo.py</code>.</sub>

```mermaid
flowchart LR
    U(["👤 Sen"]) -- hedef · kırmızı çizgiler --> C["🧠 Koordinatör<br/>böler · denetler · commit"]
    C -- "istek/" --> K[("📁 kanal/")]
    K --> CX["⚙️ Uygulayıcı<br/>kod · test"] & LU["📝 Salt okuma<br/>taslak · denetim"] & H["🔎 Araştırma<br/>tarayıcı · kaynak"] & HK["⚡ Betik işçi<br/>API · bütçe tavanı"]
    CX & LU & H & HK -- "sonuc/ + öz denetim" --> K
    K -- SONUÇ --> C
    C -- "KABUL / DÜZELT" --> K
```

## Hızlı başlangıç

**En hızlısı: yapay zekâ ajanın kursun.** Proje klasöründe Claude Code'a, Codex'e ya da herhangi bir kodlama ajanına şunu yapıştır:

```text
Bu projeye agent-topography'yi kur: https://raw.githubusercontent.com/Helyosfer/agent-topography/main/INSTALL.md adresindeki adımları izle
```

Ajan `topo`'yu kurar, projeden çıkarabildiklerini kendisi bulur (test komutu, dil, koordinatör olarak kendisi), hangi başka ajanları kullandığını sana bir kez sorar, ayar dosyasını ve kanalı yazar, koruma kancasını kurar ve kanalı kendine MCP araçları olarak bağlar. İzlediği adımların tamamı [`INSTALL.md`](INSTALL.md)'de.

**Elle:** Python 3.11+; başka bağımlılık yok. Windows, macOS ve Linux.

**Bir kez kur** (ikisi de olur; ikisi de PATH'e `topo` komutunu ekler):

```bash
pipx install git+https://github.com/Helyosfer/agent-topography
uv tool install git+https://github.com/Helyosfer/agent-topography
```

**Sonra proje klasöründe:**

```bash
topo init --language tr    # birkaç soru sorar, topography.toml yazar
topo setup --dry-run       # ne oluşturacağını gösterir
topo setup                 # kanal, her ajanın talimatı, başlatma metinleri
topo doctor                # bilinen kurulum hatalarını yakalar
topo guard install         # her ajanın commit'inde makinenin tuttuğu kurallar
```

Hiçbir şey kurmadan denemek için: `uvx --from git+https://github.com/Helyosfer/agent-topography topo init` (günlük kullanımda kur: kancalar ve üretilen talimatlar kurulu kopyayı gösterir). Klonlamayı mı seviyorsun? Repoyu `git clone` ile al, aynı komutları `python tools/channel.py …` ve `python tools/guard.py …` olarak çalıştır.

`setup` kanal klasörünü kurar ve her ajan için **şerit türüne göre** kuralları eklenmiş sürekli talimatı ve bir kez yapıştırılacak başlatma metnini (`BASLAT.md`) üretir. Koordinatörün başlatma metnini baş ajanına, her şeridinkini kendi ajanına yapıştır; döngü kendi kendine döner.

Ayar anahtarları her dilde İngilizcedir. `language = "tr"` olunca talimatlar, klasör adları (`istek/ isleniyor/ sonuc/ arsiv/`) ve günlük (`GUNLUK.md`) Türkçe üretilir.

**Ya da MCP araçları olarak.** `topo mcp` kanalı bir MCP sunucusu olarak açar. Claude Code, Codex, Cursor, Gemini CLI ya da herhangi bir MCP istemcisi kabuk komutu yerine araç çağrısıyla istek açar, sonuç bekler, inceler ve iş alır ([ayrıntılar](docs/tr/OZELLESTIR.md#mcp-sunucusu)):

```bash
pipx install --force "agent-topography[mcp] @ git+https://github.com/Helyosfer/agent-topography"
claude mcp add topography -- topo mcp --config /yol/topography.toml
codex mcp add topography -- topo mcp --config /yol/topography.toml
```

**Başa hangi ajan geçeceğini sen seçersin.** Koordinatör, `[coordinator]` bölümüne ne yazarsan odur: yanında Codex olan Claude Code, ya da tersi ([`examples/codex-leads.toml`](examples/codex-leads.toml)): Codex yönetir, Claude Code onun şeridinde çalışır. Gemini, Cursor ya da dosya okuyup yazabilen herhangi bir ajan da olur.

| Hazır ayar | Ne |
|---|---|
| [`examples/turkish.toml`](examples/turkish.toml) | Türkçe kanal: koordinatör + uygulayıcı + araştırmacı + betik işçi (`topo init --language tr`) |
| [`examples/two-agents.toml`](examples/two-agents.toml) | En küçüğü: bir web uygulamasında Claude + Codex (`topo init --layout two-agents`) |
| [`examples/five-agents.toml`](examples/five-agents.toml) | Bu deponun anlattığı düzen: beş ajan, dört kota havuzu, motor kilidi |
| [`examples/codex-leads.toml`](examples/codex-leads.toml) | Roller ters: Codex koordinatör, Claude Code şerit |

## Dört fikir

1. **Ajanlar API ile değil, dosyayla haberleşir.** Tek kanal klasörü; her ajana aynı yapıda bir şerit (`istek/ → isleniyor/ → sonuc/ → arsiv/`), bir nabız dosyası ve tek ortak günlük. Dosya okuyup yazabilen her araç katılabilir.
2. **"BİTTİ" yetmez.** Her ajan önce kendi işini denetler (her kabul ölçütü ✔/✘ + kanıt, ayrıca neyi *doğrulamadığı*). Koordinatör kanıta kendisi bakar ve `KABUL` ya da `DÜZELT` yazar. Doğru bir `DURDU` başarıdır.
3. **Güven onayla değil, kapılarla kurulur.** Ajanlar senden onay beklemez; çünkü neyi yapamayacakları yazılı (ödeme, giriş, mesaj, geri alınamaz adım), çarpışma kurallarla yönetilir (kilit, worktree, kuyruk sınırı, açık yollarla commit) ve kota yönetilir (%90 kuralı, `limit` nabzı, API bütçe tavanı).
4. **En önemli kuralları makine tutar.** [`guard.py`](tools/guard.py), `git add -A`'yı, `git commit -a`'yı, force-push'u, `--no-verify`'ı, `ANTHROPIC_API_KEY` ayarlamayı ve dokunulmaz dosya ya da klasör değişikliğini reddeder; hem Claude Code kancası hem de her ajanın takıldığı git pre-commit kancası olarak.

## Günlük kullanım

| Komut | Ne yapar |
|---|---|
| `channel.py status` | Kuyruklar, nabızlar, kilit, DUR anahtarı |
| `channel.py request --lane codex --name giris-hatasi --title "…"` | Doğru kimlikle, kuyruk sınırına uyarak istek açar |
| `channel.py watch` | Koordinatörün izleyicisi: yeni sonuçta ya da duran ajanda uyanır |
| `channel.py lock acquire / release / status` | Paylaşılan tek ağır kaynak için yarışa dayanıklı kilit (motor, GPU, emülatör) |
| `channel.py stop` · `resume` | Acil durdurma: her ajan sıradaki döngü adımında durur |
| `topo ui` | Tarayıcıda [kontrol paneli](docs/tr/OZELLESTIR.md#kontrol-paneli). Normal: Codex, Claude ya da Antigravity ile konuş, düşünce gücünü her mesajda seç. Gelişmiş: seni bekleyenler, bütün şeritler, denetim ve durdurma düğmeleri |
| `channel.py reclaim --lane codex` | Duran şeridin bekleyen işini koordinatöre alır |
| `channel.py setup --refresh` | Ayar değişince talimatları yeniden üretir; günlüğe, isteklere ve elle düzenlediklerine dokunmaz |

![Normal panel: Codex ile sohbet, düşünce gücü her mesajda seçiliyor](docs/assets/chat.tr.png)

![Gelişmiş panel: üstte seni bekleyenler, altında her şerit, işlerin üzerinde ilerlediği bir yol olarak](docs/assets/ui.tr.png)

## Doğduğu düzen

| Ajan | Kota havuzu | Rol |
|---|---|---|
| **Claude Opus 5.5** (Claude Code) + Opus/Sonnet alt ajanlar | Claude Max | İşi böler, istek yazar, her sonucu denetler, mimari, commit |
| **Codex** (GPT-6.2 Sol) | ChatGPT Plus | Kabul ölçütü yazılı uygulama, test, bot koşusu |
| **Luna** | ChatGPT Plus (ortak) | Salt okuma: çeviri taraması, belge tazeliği, metin denetimi |
| **Hidrojen** (Antigravity) | Google AI Pro | Tarayıcı: makale, lisans, fiyat, ücretsiz varlık |
| **Haiku 5.5** (Claude API) | Ön ödemeli kredi, tavanlı | Kuyruğa bakan betik: özet, tutarlılık, ön denetim |
| **Sen** | — | Döngüyü bir kez başlatırsın; giriş, ödeme, son karar |

Sahada 12 gün: **91** iş paketi, **357** günlük satırı, **135** KABUL kararı, otomasyon testi **75 → 109**, hiçbiri gevşetilmedi. Ayrıntı: [Topografi](docs/tr/TOPOGRAFI.md).

## Depoda ne var?

| Yol | Ne |
|---|---|
| [`topography.toml`](topography.toml), [`examples/`](examples) | Ayar dosyaları |
| [`tools/channel.py`](tools/channel.py) | Kurulum ve günlük komutlar (kuruluysa `topo …`) |
| [`tools/guard.py`](tools/guard.py) | Kesin kuralları zorlayan kancalar |
| [`tools/ui_server.py`](tools/ui_server.py), [`tools/agents.py`](tools/agents.py), [`tools/ui/`](tools/ui) | Kontrol paneli (`topo ui`) |
| [`tools/mcp_server.py`](tools/mcp_server.py) | Kanal, MCP araçları olarak (`topo mcp`) |
| [`tools/api-worker.py`](tools/api-worker.py) | Betik şeridi: bütçe tavanlı Claude API işçisi (`pip install anthropic`) |
| [`tools/set-key.ps1`](tools/set-key.ps1), [`tools/start-worker.ps1`](tools/start-worker.ps1) | Gizli anahtar girişi ve tek kopya başlatıcı (Windows) |
| [`templates/tr/`](templates/tr), [`templates/en/`](templates/en) | `setup`'ın ürettiği her şey; metni değiştirmek için düzenle |
| [`pyproject.toml`](pyproject.toml), [`agent_topography/`](agent_topography) | Kurulabilir paket: `topo` komutu yukarıdaki araçları çağırır |
| [`tests/`](tests) | `python -m pytest` (`pip install pytest mcp` gerekir); CI Linux, Windows ve macOS'ta koşar |
| [`docs/tr/`](docs/tr) | [Topografi](docs/tr/TOPOGRAFI.md) · [Protokol](docs/tr/KANAL-PROTOKOLU.md) · [Özelleştir](docs/tr/OZELLESTIR.md) · [Saha notları](docs/tr/SAHA-NOTLARI.md) · [Bir yapay zekâ ajanıyla kurulum](docs/tr/AI-KURULUM.md) |
| [`manifest/`](manifest) | Bu düzenin kullandığı MCP'ler, eklentiler ve skill'ler |
| [`CHANGELOG.md`](CHANGELOG.md) | Her sürümde ne değişti |

Model ve abonelik adları örnektir; protokol hiçbir şirkete bağlı değildir. Bu depoda **gizli bilgi yoktur**: anahtar, şifre, sunucu adresi ya da kişisel veri yok.

Tüketici aboneliklerini 7/24 gözetimsiz çalıştırmadan önce kullanım koşullarına bak; başsız (headless) çalışan bir işçi için harcama tavanlı bir API anahtarı daha sağlam seçenektir.

## Lisans

[MIT](LICENSE)
