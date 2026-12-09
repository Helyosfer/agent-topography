# Kendi düzenini kur

Bu depo bir kişinin düzenini anlatıyor ([`TOPOGRAFI.md`](TOPOGRAFI.md)). Bu sayfa ise **senin** düzenini kurmanı anlatıyor: kendi projen, kendi abonelikleriyle hangi ajanlara sahipsen onlar, kendi kuralların.

Düzenleyeceğin tek dosya [`topografi.toml`](topografi.toml). Gerisini `araclar/kanal.py` üretir: kanal klasörünü, rol tablosunu, her ajanın talimatını ve her ajana yapıştıracağın başlatma metnini.

---

## 10 dakikada kurulum

**Gerekenler:** Python 3.11+ (ek paket yok), git. Windows, macOS ve Linux'ta çalışır.

**1. Depoyu al.** Kendi değişikliklerini saklamak istiyorsan GitHub'da *fork* et, sonra:

```bash
git clone https://github.com/<senin-adın>/ajan-topografisi
cd ajan-topografisi
```

**2. `topografi.toml`'u düzenle.** En azından:

- `[proje]` → `ad`, `aciklama`, `depo` (kodunun olduğu klasör), `kanal` (kanalın kurulacağı boş bir klasör; deponun **dışında** olsun)
- `[koordinator]` → işi bölen ve denetleyen ajan (çoğu kişi için Claude Code)
- `[[ajan]]` blokları → elindeki her yardımcı ajan için bir blok. Olmayanı sil, yenisini kopyala-yapıştır.
- `[kurallar]` → `test_komutu` ve projene özel `kirmizi_cizgiler`

Hazır örnekten başlamak istersen: [`ornekler/iki-ajan.toml`](ornekler/iki-ajan.toml) (Claude + Codex, web projesi) ya da [`ornekler/bes-ajan.toml`](ornekler/bes-ajan.toml) (bu deponun anlattığı düzen).

**3. Önce kuru dene, sonra kur:**

```bash
python araclar/kanal.py kur --kuru     # hiçbir şey yazmadan ne yapılacağını gösterir
python araclar/kanal.py kur
```

Ayarda `<…>` biçiminde doldurulmamış yer kalmışsa sonda uyarır.

**4. Ajanları başlat.** Kurulum sonunda yollar yazılır:

- Koordinatör oturumuna `<kanal>/koordinator/BASLAT.md` içindeki metni yapıştır.
- Her ajana kendi şeridindeki `<kanal>/<şerit>/BASLAT.md` metnini yapıştır.
- Betik işçi varsa: `python araclar/haiku-isci.py --ayar topografi.toml` (API anahtarı için aşağıya bak).

**5. İzle:**

```bash
python araclar/kanal.py durum
```

Bitti. Bundan sonra koordinatör istek yazar, ajanlar sonuç bırakır, sen yalnız giriş, ödeme ve son kararlar için devreye girersin.

---

## Ayar dosyası

### `[proje]`

| Alan | Ne | Örnek |
|---|---|---|
| `ad` | Projenin adı; her talimatın başında geçer | `"Web uygulamam"` |
| `aciklama` | Tek cümle; ajanlar bağlamı buradan alır | `"Next.js SaaS, tek geliştirici"` |
| `depo` | Kodun klasörü. `~` ve ortam değişkenleri açılır | `"~/kod/uygulamam"` |
| `kanal` | Kanal klasörü. Yoksa oluşturulur | `"~/kod/uygulamam-kanal"` |

### `[koordinator]`

| Alan | Ne |
|---|---|
| `ad`, `arac`, `model`, `kota` | Rol tablosunda ve talimatlarda görünür |
| `alt_ajanlar` | Koordinatör işi kendi alt ajanlarına nasıl dağıtıyor (yoksa `""`) |
| `worktree` | Koordinatörün ayrı `git worktree`'si. Yazma yetkili bir şeritle aynı depoda çalışıyorsan kullan; uygulayıcı oraya yazmaz. Yoksa `""` |

### `[kurallar]`

| Alan | Varsayılan | Ne |
|---|---|---|
| `kota_esigi` | `90` | Bu kullanım yüzdesinde ajan yeni istek almaz |
| `kuyruk_siniri` | `2` | Şerit başına en çok bekleyen istek (`kanal.py istek` bunu uygular) |
| `nabiz_dk` | `30` | Bu kadar dakika nabız yoksa (ve iş bekliyorsa) "ajan durdu" |
| `baglam_esigi`, `baglam_siniri` | `35`, `40` | Koordinatörün bağlam eşikleri (%) |
| `yer_tutucu_eposta` | `ajan@example.org` | E-posta isteyen API'ler için; kişisel adresin asla dışarı çıkmaz |
| `test_komutu` | `""` | Uygulayıcıların her işte koşacağı tam test |
| `kirmizi_cizgiler` | `[]` | Projene özel yasaklar; her talimatın sonuna eklenir |
| `dokunulmaz_dosyalar` | `[]` | Hiçbir ajanın değiştirmeyeceği dosyalar (SHA256 ile denetlenir) |

### `[kurallar.kilit]`

Aynı anda yalnız bir ajanın kullanabileceği ağır bir kaynak varsa (oyun motoru, GPU, emülatör, yerel veritabanı):

| Alan | Ne |
|---|---|
| `etkin` | `true` ise talimatlara kilit kuralı eklenir |
| `kaynak` | İnsan okunur ad |
| `surec_deseni` | Kaynağın süreç adını yakalayan düzenli ifade; `kanal.py kilit al` bu süreç çalışıyorsa kilidi vermez |

### `[[ajan]]`

| Alan | Ne |
|---|---|
| `ad` | Görünen ad |
| `serit` | Klasör adı: küçük harf, rakam, tire (`codex`, `arastirma`) |
| `tur` | `uygulayici`, `salt-okuma`, `arastirma` ya da `betik` (aşağıda) |
| `arac`, `model`, `kota` | Rol tablosu için |
| `isler` | Bu şeride hangi işlerin gideceği; koordinatör yönlendirmeyi buna göre yapar |
| `bekleme_dk` | Kuyruk boşken kaç dakikada bir bakacağı |
| `ek_kurallar` | Yalnız bu şeride özel kurallar |
| `butce_tavani_usd` | Yalnız `betik` için: harcama tavanı |

---

## Şerit türleri

Her tür, ortak kurallara (döngü, öz denetim, %90 kuralı, güvenlik) **kendi kurallarını** ekler. Kuralların tam metni [`sablon/talimat/`](sablon/talimat) altında.

| Tür | Depoya yazar mı? | Tipik araç | Ne için | Ek kurallar |
|---|---|---|---|---|
| `uygulayici` | Evet, commit eder | Codex, ikinci bir Claude Code, Cursor | Kabul ölçütü yazılı kod işi, test | Yalnız istekteki dosyalar, DOKUNMA LİSTESİ, `git add -A` yok, testi gevşetme yok, koordinatörün worktree'sine yazma yok |
| `salt-okuma` | Hayır | Ucuz bir model, ikinci bir sohbet | Çeviri taraması, belge denetimi, metin taslağı | Depoda hiçbir değişiklik yok; çıktılar yalnız `taslak/` altına |
| `arastirma` | Hayır | Tarayıcısı olan ajan (Antigravity vb.) | Kaynak, lisans, fiyat, ücretsiz varlık | Künye doğrulama, en çok 25 kelime alıntı, korsan kaynak yok, NC lisans yok, inen her dosya raporda |
| `betik` | Hayır | `araclar/haiku-isci.py` | Özet, tutarlılık, ön denetim | Sohbet ajanı değil; bütçe tavanı, yalnız izinli köklerden okur |

**Hangisini seçeyim?** Ajan kod yazıp commit edecekse `uygulayici`. Okuyup yazı üretecekse `salt-okuma`. Tarayıcı kullanacaksa `arastirma`. API kredin varsa ve ucuz, hızlı metin işleri için bir betik istiyorsan `betik`.

---

## Sık senaryolar

**Yalnız Claude Code ve Codex'im var.** [`ornekler/iki-ajan.toml`](ornekler/iki-ajan.toml)'u kopyala. Koordinatör Claude, tek şerit Codex.

**Tek aboneliğim var.** Koordinatörü ve uygulayıcıyı aynı araçta iki ayrı oturum olarak aç. Kota havuzu aynı olduğu için iş bölümünün kazancı bağlam izolasyonudur: koordinatörün bağlamı temiz kalır.

**Koordinatör Claude değil.** `[koordinator]`'daki adları değiştir. Başlatma metni araçtan bağımsız; alt ajan desteği yoksa `alt_ajanlar = ""` bırak.

**Mac / Linux kullanıyorum.** `kanal.py` ve `haiku-isci.py` her yerde çalışır. `.ps1` dosyaları yalnız Windows kolaylığıdır. API anahtarını kabuk profiline yaz: `export KANAL_ISCI_KEY=…` (dosyaya değil, `~/.zshrc` gibi yalnız senin okuduğun bir yere).

**Yeni bir şerit eklemek istiyorum.** `topografi.toml`'a bir `[[ajan]]` bloğu ekle, `kanal.py kur` çalıştır. Var olan şeritler ve günlük etkilenmez.

**Bir kuralı değiştirdim.** `kanal.py kur --yenile` çalıştır: README, TALIMAT ve BASLAT dosyaları yeniden üretilir. Ajanlara "TALIMAT.md'yi yeniden oku" de. `GUNLUK.md`, `devir.md`, nabızlar, istekler ve sonuçlar asla yeniden yazılmaz.

**Bir ajanın talimatını elle düzenledim, `--yenile` ezmesin.** Dosyanın ilk satırındaki `<!-- topografi.toml'dan üretildi … -->` yorumunu sil. `--yenile` o dosyayı korur.

**Kendi kural metinlerimi istiyorum.** [`sablon/`](sablon) altındaki Markdown dosyalarını düzenle. `{{alan}}` yer tutucuları ayardan dolar.

---

## Günlük kullanım

```bash
python araclar/kanal.py durum                                   # şeritlerin kuyruğu, nabzı, kilit
python araclar/kanal.py istek --serit codex --ad giris-formu \
       --baslik "Giriş formuna doğrulama ekle"                  # doğru kimlikle boş istek açar
python araclar/kanal.py bekle                                   # koordinatörün izleyicisi (arka planda)
python araclar/kanal.py kilit durum                             # paylaşılan kaynak kimde
```

`bekle` çıkış kodları: `0` yeni sonuç geldi · `2` bir ajanın nabzı durdu · `1` süre doldu. Koordinatör bunu arka planda koşturup çıktısına göre uyanır.

## API betik işçisi (isteğe bağlı)

```bash
pip install anthropic
# anahtar: Windows → araclar/anahtar-gir.ps1   ·   Mac/Linux → export KANAL_ISCI_KEY=…
python araclar/haiku-isci.py --ayar topografi.toml --kuru   # API'ye gitmeden dene
python araclar/haiku-isci.py --ayar topografi.toml          # sürekli döngü
```

Anahtar bilerek `ANTHROPIC_API_KEY` adıyla değil `KANAL_ISCI_KEY` adıyla okunur: standart ad ortamda durursa Claude Code da abonelik yerine API'den ücretlenebilir. Fiyat sabitleri `haiku-isci.py`'nin başında; kendi modelinin güncel fiyatıyla doğrula.

---

## Paylaşmadan önce

Kendi `topografi.toml`'unu fork'unda herkese açık tutacaksan içinde **gizli bilgi olmasın**: anahtar, parola, sunucu adresi, kişisel e-posta yok. Yollar ve kurallar sorun değil. Gerekirse kendi ayarını `topografi.local.toml` gibi bir adla tut (`.gitignore`'da) ve `--ayar` ile ver.
