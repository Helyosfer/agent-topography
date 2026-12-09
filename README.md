# Ajan Topografisi

**Tek kişilik bir stüdyoda beş yapay zekâ ajanını tek bir dosya kanalıyla çalıştırmak: roller, yönlendirme, denetim döngüsü ve kota mühendisliği.**

[English](README.en.md) · [Topografi (v2)](TOPOGRAFI.md) · [KANAL protokolü](KANAL-PROTOKOLU.md) · [Şablon](sablon/KANAL) · [Araçlar](araclar)

---

Tek bir modelle büyük bir projeyi tek başına yürütünce iki duvara çarpılıyor: **bağlam kirleniyor** ve **en pahalı modelin kotası hafif işlere eriyor.** Bu depo, bunu "daha iyi bir model" yerine **iş bölümüyle** çözen gerçek bir düzeni anlatıyor ve kopyalanabilir hâle getiriyor.

Düzen, bir Unreal Engine 5 / C++ oyun projesinde (fizik tabanlı bir simülatör ve üzerine kurulu adli inceleme oyunu) aylardır yürüyen oturumlardan çıktı.

```mermaid
flowchart LR
    U(["👤 Kullanıcı"]) -- hedef · sınırlar --> C["🧠 Claude Opus 5.5<br/>baş mühendis ve denetçi"]
    C -- istek/ --> K[("📁 KANAL/")]
    K --> CX["⚙️ Codex<br/>uygulama"] & LU["📝 Luna<br/>salt okuma"] & H["🔎 Antigravity<br/>tarayıcı araştırma"] & HK["⚡ Haiku API<br/>betik işçi"]
    CX & LU & H & HK -- "sonuc/ + öz denetim" --> K
    K -- SONUÇ --> C
    C -- "KABUL / DÜZELT" --> K
```

## Üç fikir

1. **Ajanlar birbirinin API'sini çağırmaz; dosyalarla konuşur.** Ortak bir `KANAL/` klasörü, her ajan için aynı yapıda bir şerit (`istek/ → isleniyor/ → sonuc/ → arsiv/`) ve tek bir günlük. Claude Code, Codex, Antigravity ve bir API betiği birbirinden habersiz, aynı düzende çalışır.
2. **"BİTTİ" yetmez.** Her ajan işini önce kendisi denetler (her kabul ölçütü ✔/✘ + kanıt); baş mühendis kanıta kendisi bakar ve `KABUL` ya da `DÜZELT` yazar.
3. **Güven onayla değil, kapılarla kurulur.** Ajanlar kullanıcıdan onay beklemez; çünkü neyi yapamayacakları yazılı (ödeme, giriş, mesaj, geri alınamaz silme), çarpışmalar kurallı (kilit dosyası, ayrı worktree, kuyruk sınırı) ve kota yönetimi otomatik (%90 kuralı, nabız, bütçe tavanı).

## Kadro

| Ajan | Kota havuzu | Rolü |
|---|---|---|
| **Claude Opus 5.5** (Claude Code) + Opus/Sonnet alt ajanlar | Claude Max | Böler, istek yazar, denetler, mimari ve tasarım kararları, commit |
| **Codex** (GPT-6.2 Sol) | ChatGPT Plus | Kabul ölçütü yazılı kod/veri işi, test, bot turu, kare karşılaştırma |
| **Luna** | ChatGPT Plus | Salt okuma: çeviri taraması, belge tazeliği, metin denetimi |
| **Hidrojen** (Antigravity) | Google AI Pro | Tarayıcı işi: makale, lisans, fiyat, ücretsiz varlık |
| **Haiku 5.5** (Claude API) | Ön ödemeli kredi | 60 sn'de bir kuyruğa bakan betik: özet, tutarlılık, ön denetim |
| **Kullanıcı** | — | Döngüyü bir kez başlatır; giriş, ödeme, son karar |

## Sahadan sayılar (12 gün)

| | |
|---|---|
| Teslim edilen iş paketi | **91** |
| Ortak günlük satırı | **357** |
| Baş mühendisin KABUL kararı | **135** |
| Otomasyon testi | **75 → 109**, hiçbiri gevşetilmedi |

Her kuralın arkasındaki olay [TOPOGRAFI.md §11](TOPOGRAFI.md#11-sahadan-sayılar-ve-dersler)'de.

## Depoda ne var?

| Yol | Ne |
|---|---|
| [`TOPOGRAFI.md`](TOPOGRAFI.md) | Topografinin tamamı: kadro, yönlendirme, denetim, eşzamanlılık, kota, kırmızı çizgiler, dersler, v1 → v2 |
| [`KANAL-PROTOKOLU.md`](KANAL-PROTOKOLU.md) | Dosya kanalının şartnamesi: klasör yapısı, kimlik, istek/sonuç biçimi, nabız, kilit |
| [`sablon/KANAL/`](sablon/KANAL) | Kopyalanabilir iskelet: README, günlük, şerit talimatı, koordinatör devir kaydı |
| [`araclar/`](araclar) | `kanal-kur.ps1` (iskeleti kurar), `kanal-bekle.ps1` (izleyici), `haiku-isci.py` (API betik işçisi), `anahtar-gir.ps1` |
| [`ornekler/`](ornekler) | Başlatma metinleri ve gerçek bir DÜZELT döngüsü |
| [`AI-KURULUM.md`](AI-KURULUM.md) + [`manifest/`](manifest) | Yeni bir makineyi bu düzene hazırlamak için **bir yapay zekâ ajanına** yazılmış kurulum talimatı |

## Kendi projende denemek

**1. Kanalı kur** (Windows PowerShell):

```powershell
git clone https://github.com/Helyosfer/ajan-topografisi
.\ajan-topografisi\araclar\kanal-kur.ps1 -Hedef 'D:\projem-kanal' -Serit codex, arastirma, okuyucu
```

**2. Yer tutucuları doldur:** `D:\projem-kanal\README.md`'deki rol tablosu ve her şeridin `TALIMAT.md`'si.

**3. Ajanları başlat:** her ajana [`ornekler/baslatma-metni.md`](ornekler/baslatma-metni.md)'deki metni bir kez ver.

**4. (İsteğe bağlı) API betik işçisi:**

```powershell
pip install anthropic
.\ajan-topografisi\araclar\anahtar-gir.ps1
.\ajan-topografisi\araclar\isci-baslat.ps1 -Kanal 'D:\projem-kanal'
```

Ya da bir yapay zekâ ajanına şunu söyle:

```
Bu depoyu klonla ve AI-KURULUM.md dosyasını baştan sona oku. Orada yazanı sırayla uygula:
önce var olanı tespit et, eksik olanı kur, mevcut ayarların üzerine yazma. Giriş, şifre ve
ödeme gerektiren yerde dur ve bana söyle. Sonda ne kurulduğunu, ne atlandığını ve neyin bende
kaldığını raporla.
```

## Uyarlarken

- Model ve abonelik adları **örnektir**; düzen, hangi araçla çalıştığınıza bağlı değil. Önemli olan her kota havuzuna kendi işini vermek.
- Betikler Windows / PowerShell 5.1 için yazıldı; protokolün kendisi işletim sisteminden bağımsız.
- Bu depoda **gizli bilgi yoktur**: token, anahtar, parola, sunucu adresi ve kişisel veri bilerek dışarıda bırakıldı. Kendi kanalını kurarken de anahtarları dosyaya değil, ortam değişkenine koy.

## Lisans

[MIT](LICENSE). Kullan, değiştir, kendi düzenine uyarla. Geri bildirim için bir issue aç.
