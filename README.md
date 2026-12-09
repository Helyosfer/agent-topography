# Ajan Topografisi

**Tek kişilik bir stüdyoda beş yapay zekâ ajanını tek bir dosya kanalıyla çalıştırmak: roller, yönlendirme, denetim döngüsü ve kota mühendisliği.**

[English](README.en.md) · **[Kendi düzenini kur](OZELLESTIR.md)** · [Topografi (v2)](TOPOGRAFI.md) · [KANAL protokolü](KANAL-PROTOKOLU.md) · [Araçlar](araclar)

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

## Kendi düzenini kur

Bir dosyayı düzenle, bir komut çalıştır. Python 3.11+ yeter, ek paket yok; Windows, macOS ve Linux'ta çalışır.

```bash
git clone https://github.com/Helyosfer/ajan-topografisi
cd ajan-topografisi
# topografi.toml'u düzenle: proje, ajanların, kotaların, kuralların
python araclar/kanal.py kur
```

`kur` komutu ayar dosyandan şunları üretir:

- kanal klasörü ve her ajan için bir şerit
- rol tablolu bir README
- her ajanın **türüne göre** kural eklenmiş `TALIMAT.md`'si (uygulayıcı, salt okuma, araştırma ya da betik)
- her ajana bir kez yapıştıracağın `BASLAT.md` metni

Adım adım rehber, bütün ayar alanları ve sık senaryolar: **[OZELLESTIR.md](OZELLESTIR.md)**.

| Hazır ayar | Ne |
|---|---|
| [`topografi.toml`](topografi.toml) | Başlangıç: koordinatör + uygulayıcı + araştırmacı + betik işçi |
| [`ornekler/iki-ajan.toml`](ornekler/iki-ajan.toml) | En küçüğü: Claude + Codex, bir web projesi |
| [`ornekler/bes-ajan.toml`](ornekler/bes-ajan.toml) | Bu deponun anlattığı düzen: beş ajan, Unreal kilidi |

Günlük kullanım:

```bash
python araclar/kanal.py durum                                         # kuyruklar, nabızlar, kilit
python araclar/kanal.py istek --serit codex --ad form --baslik "…"    # doğru kimlikle yeni istek
python araclar/kanal.py bekle                                         # koordinatörün izleyicisi
```

Kurulumu bir yapay zekâ ajanına da yaptırabilirsin:

```
Bu depoyu klonla ve AI-KURULUM.md dosyasını baştan sona oku. Orada yazanı sırayla uygula:
önce var olanı tespit et, eksik olanı kur, mevcut ayarların üzerine yazma. topografi.toml'u
benimle birlikte doldur. Giriş, şifre ve ödeme gerektiren yerde dur ve bana söyle. Sonda ne
kurulduğunu, ne atlandığını ve neyin bende kaldığını raporla.
```

## Depoda ne var?

| Yol | Ne |
|---|---|
| [`OZELLESTIR.md`](OZELLESTIR.md) | **Kendi düzenini kurma rehberi:** ayar alanları, şerit türleri, senaryolar |
| [`topografi.toml`](topografi.toml) | Düzenleyeceğin tek dosya |
| [`TOPOGRAFI.md`](TOPOGRAFI.md) | Örnek düzenin tamamı: kadro, yönlendirme, denetim, eşzamanlılık, kota, kırmızı çizgiler, dersler, v1 → v2 |
| [`KANAL-PROTOKOLU.md`](KANAL-PROTOKOLU.md) | Dosya kanalının şartnamesi: klasör yapısı, kimlik, istek/sonuç biçimi, nabız, kilit |
| [`araclar/`](araclar) | `kanal.py` (kur, durum, istek, bekle, kilit), `haiku-isci.py` (API betik işçisi), Windows için `anahtar-gir.ps1` ve `isci-baslat.ps1` |
| [`sablon/`](sablon) | Üretilen dosyaların şablonları; kural metinlerini buradan değiştirebilirsin |
| [`ornekler/`](ornekler) | Hazır ayarlar ve gerçek bir DÜZELT döngüsü |
| [`AI-KURULUM.md`](AI-KURULUM.md) + [`manifest/`](manifest) | Yeni bir makineyi bu düzene hazırlamak için **bir yapay zekâ ajanına** yazılmış kurulum talimatı |

## Uyarlarken

- Model ve abonelik adları **örnektir**; düzen, hangi araçla çalıştığınıza bağlı değil. Önemli olan her kota havuzuna kendi işini vermek.
- Bu depoda **gizli bilgi yoktur**: token, anahtar, parola, sunucu adresi ve kişisel veri bilerek dışarıda bırakıldı. Kendi ayarını herkese açık bir fork'ta tutacaksan sen de anahtarları dosyaya değil, ortam değişkenine koy.

## Lisans

[MIT](LICENSE). Kullan, değiştir, kendi düzenine uyarla. Geri bildirim için bir issue aç.
