# Saha notları: olaylardan doğan kurallar

**Bu depodaki her kural, o kural yokken bir şeyler ters gittiği için var.** Bu sayfa, birkaç projemde (bir oyun, web uygulamaları, bir e-posta aracı, bir bot, bir video hattı) kendini kanıtlamış pratikleri topluyor ve her biri için ne olduğunu, kuralın bugün ne olduğunu ve deponun onu nerede uyguladığını söylüyor.

Aralık 2026'da öteki projelerimi ve ajan ayarlarımı, topografide henüz olmayan pratikler için taradım. Yaklaşık 50 aday çıktı. Aşağıdakiler eklendi; sondakiler ise gerekçesiyle bilerek dışarıda bırakıldı.

"Uygulayan" sütununun anlamı:
**araç** = bir komut ya da kanca bunu reddeder veya yakalar · **şablon** = üretilen her talimat dosyasına yazılır · **belge** = yalnız yönlendirme

Kanal dosya adları burada Türkçe kanaldaki (`language = "tr"`) hâliyle geçer; İngilizce kanaldaki karşılıkları parantez içinde.

---

## 1. Yalnız makinenin tutabildiği kurallar

En büyük boşluk basitti: her kural yazıda yaşıyordu. Bir cümleyi unutan ajan kuralı çiğner. Artık en sık kaçan hatalar kodla reddediliyor.

| Kural | Ne oldu | Uygulayan |
|---|---|---|
| `git add -A` yok; yalnız açık yollar | Bir commit, başka bir ajanın yarım kalmış dosyalarını da süpürdü | **araç** `guard.py claude-hook` + şablon |
| Force-push yok, `--no-verify` yok | Bağlam sıkıştırması kalıcı bir kuralı düşürünce geçmiş yeniden yazıldı | **araç** `guard.py claude-hook` |
| Dokunulmaz dosyalar asla değişmez | Doğru bayraklar olmadan yapılan bir başlatma, kullanıcının bir ayar dosyasını yeniden yazdı; yedeği yoktu | **araç** `guard.py pre-commit` (her ajan, her araç) + `guard.py checksums` + şablon |
| `ANTHROPIC_API_KEY` asla ayarlanmaz | Bu değişken ortamdayken Claude Code abonelik yerine API'den ücretlendirebiliyor | **araç** `guard.py claude-hook`, `channel.py doctor` |
| DUR anahtarı | Beş ajanı elle durdurmak beş pencere ve birini atlamak için beş şans demek | **araç** `channel.py stop` / `resume` + şablon (her döngü önce `DUR.txt`'ye bakar; İngilizce kanalda `STOP.txt`) |

`guard.py install` pre-commit kancasını depoya ve koordinatörün worktree'sine koyar; `guard.py claude-hook --print-settings` Claude Code kanca bloğunu basar. Ayar dosyası bozuksa kancalar hatayı yüksek sesle yazar ama açık kalır; bir yazım hatası hiçbir ajanı bütün araçlardan kilitlemez.

**Ders:** kalıcı kurallar ajanın her oturum okuduğu dosyalarda (talimat dosyaları, proje belleği) ya da kancalarda durur, asla yalnız sohbette değil. Bağlam sıkıştırması sohbeti sessizce düşürür.

## 2. Dürüst sonuçlar

| Kural | Neden | Uygulayan |
|---|---|---|
| **Doğru bir DURDU başarıdır** ve KABUL alır. İstek yanlışsa koordinatör bunu günlükte kendi hatası olarak yazar. "Değişiklik gerekmiyor" geçerli bir sonuçtur. | Durduğu için cezalandırılan ajan zorlamayı öğrenir. Aynı akşamki iki duruşun (bir şartnamede yanlış ölçek, "CC0" bir dokunun içinde gerçek marka logoları) ikisi de haklıydı. | şablon (README, koordinatör başlatma metni) |
| **Sürprizde dur.** Beklenmeyen hata, kırılan test, istekte yazan yerde olmayan dosya, isteğin dışına taşan iş: kendi yarım değişikliklerini geri al ve raporla. | Zayıf modeller doğaçlama yapınca savrulur. Orta seviye bir modele verilen büyük bir istem, 66 commit'lenmemiş dosyayla yarım döndü; "sürprizde dur" kuralıyla küçük numaralı görevler bunu çözdü. | şablon |
| **Bir istek = bir commit.** Değişiklik istekte adı geçmeyen dosyalara yayılıyorsa dur. | Her değişiklik denetlenebilir ve geri alınabilir kalır. | şablon (uygulayıcı) |
| Her sonuçta **"Doğrulanmayanlar" bölümü:** raporun kanıtlamadığı şeyler (çalıştırılmadı, test edilmedi, tahmin). | "Yapılmadı: bot başlatılmadı, canlı çağrı yok" diye listeleyen bir güvenlik incelemesi, listelemeyenden daha işe yaradı. | şablon (sonuç biçimi) |
| **Devralan oturum hiçbir şeye güvenmez.** Devam etmeden önce tam testi yeniden koşar ve iddia edilen çıktıların var olduğunu kontrol eder. | Bir devralmada, önceki ajanın "dördüncü tur" dediği işin hiç dosya üretmediği ortaya çıktı. | şablon (koordinatör başlatma metni, devir) |
| **Hata düzeltmeleri kırmızı testle başlar.** | Testin hatayı yakalayabildiğini ve düzeltmenin hatayı giderdiğini kanıtlar. | şablon (uygulayıcı) |
| **Yerelde yeşil, yeşil değildir.** CI kırılıyor ve senin makinende geçiyorsa önce CI'ın ortamını kur. | Tür denetimleri yerelde daha yeni bir çalışma zamanında geçti, CI'da eskisinde kırıldı. | şablon (uygulayıcı) |

## 3. Kim neye karar verir

| Kural | Neden | Uygulayan |
|---|---|---|
| **Model değiştirerek deneme yok.** Bir ajanın reddettiği iş başka bir ajana ya da modele yeniden sunulmaz; koordinatör onu kullanıcıya götürür. | Ret bir güvenlik sinyalidir. Etrafından dolaşıp razı olan modeli bulmak onu boşa çıkarır. Paralel bir model bir işi bir kez reddetti; iş başkasına verilmedi, iptal edildi. | şablon (README, koordinatör) |
| **Şeritler üzerinden aklama yok.** Kapsam dışı iş başka bir şeride yazdırılarak yaptırılamaz; şeritten şeride istekler `Bilgi: koordinatör` taşır. | Salt okuma bir ajanın, yazma yetkili bir ajana kendisinin yapamayacağı işi yaptırmasını önler. | şablon (v2'den beri) |
| **Araştırma kanıt toplar, karar vermez.** Karşılaştırmalar seçenekler ve artı/eksilerle biter. | Ürün, hukuk ve lisans kararları kullanıcıda kalır. | şablon (araştırma) |
| **Araştırma işi asla bekletmez.** Her kaynak isteği hangi soruyu yanıtladığını söyler; kaynak yoksa aynı soruyu yanıtlayan başka biri aranır; o arada sayı TAHMİN olarak kullanılır. | Yavaş dış araştırma kritik yolun dışında kalır. | şablon (araştırma) |
| **Yalnız kırmızı çizgilerde sor.** Yetki alanının içinde ajan makul seçeneği seçer ve gerekçesini günlüğe yazar. Yalnız kullanıcının atabileceği adımlar soru olarak değil, bilgi olarak raporlanır. | Sürekli soru, gözetimsiz koşuyu imkânsız kılar. | şablon (koordinatör) |
| **Kullanıcıyı bekleyen kararlar** ve **denenip vazgeçilenler (yeniden önerme)** devir dosyasının bölümleridir. | Reddedilmiş bir özellik haftalar sonra yeniden önerildi; bekleyen silmeler ve sistem değişiklikleri hiçbir zaman bir ajanın yapacağı iş değildi. | şablon (devir) |

## 4. Kanalı canlı tutmak

| Kural | Ne oldu | Uygulayan |
|---|---|---|
| **Nabzı duran şeridi geri almak:** günlüğe bir son saat yaz ("15:30'a dek nabız yoksa P72'yi ben alırım"), sonra bekleyen işini `koordinator/alinan/`'a (`coordinator/taken/`) taşı ve kendin yap. Sonuç ikisini birden anar ("kod: şerit, doğrulama: koordinatör"). | Bir şerit kullanım limitiyle koşunun ortasında durdu ve bayat bir kilit bıraktı; koordinatör çalışan süreç olmadığını doğruladı, kilidi kaldırdı ve işi bitirdi. | **araç** `channel.py reclaim` (nabız tazeyken reddeder) |
| **Bağlı şeritler birlikte durur.** Bir kota havuzunu ya da bir iş zincirini başka bir şeritle paylaşan şerit, o şerit `limit` ya da `durdu` dediğinde durur. | Salt okuma bir şerit, üst şeridi dururken paylaşılan kotada boşta dönmeyi sürdürdü. | **araç** ayardaki `stop_with = "<şerit>"` kuralı üretir |
| Her işten sonra **çıkış listesi:** `git status` temiz, HEAD uzak dalla aynı, kilit bırakıldı, kendi süreçlerinden hiçbiri kalmadı, dokunulmaz dosya özetleri aynı, koşu çıktıları geri alındı. | Paylaşılan ağaçta bırakılan yan etkileri, onlara yol açan ajan değil, sonraki ajan buldu. | şablon (uygulayıcı) |
| **Arkada hiçbir şey çalışır bırakma.** Hiçbir arka plan süreci, zamanlanmış görev ya da yoklama otomasyonu işten uzun yaşamaz. | Bir uygulayıcının 5 dakikalık yoklama otomasyonu, kuyruğu boşaldıktan sonra da çalışmayı sürdürdü; bir işçi kullanıcının isteğiyle durduruldu. | şablon |
| **Koordinatör için kota merdiveni.** Kendi penceresinin %90'ında: günlük, commit, push, devir güncellemesi ve sonraki oturumu yenilenmenin hemen sonrasına zamanla. Kalana sığmayacak kadar büyük iş ikiye bölünür, her yarı test edilip gönderilir. | Koordinatörde başkaları için %90 kuralı vardı, kendisi için yoktu. | şablon (koordinatör) |
| **Bağlam hijyeni** %35 / %40'ta kalır. | v2. | şablon |

## 5. Denetlenebilir istekler

| Pratik | Neden | Uygulayan |
|---|---|---|
| **Önce oku:** isteği aynı türden sorunu çözmüş geçmiş bir commit'e ya da dosyaya yönlendir. | Keşif token'larını azaltır; ajan bilinen iyi bir kalıptan başlar. | şablon (istek biçimi) |
| **Değişmezler:** birebir aynı çıkması gereken sayılar (test adetleri, bot tabanları, kilitli veri); önce ve sonra kontrol edilir. | "Başka hiçbir şey bozulmadı" bir görüş değil, bir fark olur. Bir sahne değişikliği "kilitli veri farkı: 0" ile kabul edildi. | şablon (istek biçimi) |
| **İzlenim değil ölçü:** "kulağa iyi geliyor" yerine LUFS cinsinden ses yüksekliği, oran olarak kontrast, piksel olarak yazı yüksekliği. | Ajanlar güvenilir biçimde göremez ve duyamaz. Sayılar KABUL / DÜZELT kararını nesnel yapar. | şablon (koordinatör) + belge |
| Salt okuma şeridinin **tazelik denetimleri:** `dosya:satır \| ne diyor \| doğrusu (commit ya da günlük satırı) \| düzeltme`. | Uzun ömürlü devir belgeleri eskir ve yanlış sayılar sonraki her ajanı yanıltır. Bir commit mesajı bir keresinde, belirtilen ölçüt değil adım sayısı olan sayılar iddia etti. | şablon (salt okuma) |

## 6. Yan etkiler ve para

| Kural | Neden | Uygulayan |
|---|---|---|
| **Yan etkili betikler varsayılan olarak kuru çalışır.** Göndermek, silmek ya da yayımlamak açık bir bayrak ister; tavanlar ayarda durur ve bir komut satırı bayrağı onları yükseltemez. | Bir betiği yanlışlıkla çalıştıran ajan zararlı bir şey yapmamış olur. | şablon (uygulayıcı) |
| **Testler gerçek veriye ve canlı servise asla dokunmaz:** geçici kopya, test hesabı, yerel sunucu. Canlı bir botun token'ını asla yerelde çalıştırma (iki kopya iki kez yanıt verir). | — | şablon (uygulayıcı) |
| İsteğin izin verdiğinin ötesinde **para ya da kredi harcayan hiçbir şey yok;** önce maliyet tahmini. Yeniden kullan, yalnız kırık parçayı yeniden üret. | Bir video düzeltmesi, tamamı için 1.032 kredi yerine tek bir bölümü yeniden üreterek 108 krediye mal oldu. | şablon |
| **API işçilerinin dolar bütçesi var;** abonelik kotalarından ayrı, her çağrının gerçek kullanımından, her çağrının geçtiği tek yolda kaydedilir. | Bir denetim, bir kod yolunun (başarısız istekler) hiç güncellemediği bir maliyet tavanı buldu. | **araç** `api-worker.py` (`butce.json` / `budget.json`, `budget_usd`) |
| **Anahtarları insan girer, ajan asla görmez:** gizli giriş, kullanıcı başına saklama, kendine ait değişken adı. | — | **araç** `set-key.ps1` |
| **Her durumun tek yazarı olur.** Bir iş başka makineye taşınınca eski durum dosyasının adını değiştir ve "burada çalıştırma" diyen bir mezar taşı bırak. Bir kanalı iki yazarlı bir bulut sürücüsü üzerinden eşitleme. | İki durum veritabanı, çift gönderim demek olurdu. | belge |
| **7/24 botlardan önce kullanım koşulları.** Bireysel abonelikler otomatik kullanımı kısıtlayabilir; başsız bir çalıştırıcı için harcama tavanlı bir API anahtarı sağlam seçenektir. | Bir araştırma şeridi bunu bir sunucu taşımasından önce buldu. | belge |

## 7. Kopyalamaya değer tarifler (yerleşik değil)

Bunlar projeye göre şekilleniyor; bu yüzden depo onları hazır vermek yerine anlatıyor:

- **Test adı izin listesi + referans kayma kapısı.** Yaklaşık 70 adı verilmiş testten biri rapordan eksikse tam test kırılır (ajan bir testi silerek geçemez); kalibre edilmiş bir değer `reference.txt`'den %1'den fazla kayarsa uyarır.
- **Tam test, projenin atılabilir bir kopyasında;** böylece test koşuları paylaşılan ağacı asla kirletmez.
- **İzlenen bağımlılık denetimi:** derlemenin başvurduğu dosyaların listesini `git ls-files` ile karşılaştır; gönderilip izlenmeyen her şeyde kır. Git'in izlemediği 16 gönderilmiş varlığı yakaladı.
- **Yutulan hatalar için cırcır kapısı:** her geniş `except`'in parmak izini commit'lenmiş bir tabana al; CI her yenisinde kırılır ve taban yalnız küçülebilir.
- **Otomasyon canlıya geçmeden gölge modu:** yalnız kararları günlüğe yaz, insan tarafından denetlenmiş bir altın kümeye karşı ölç, boş değişkenli bir kapatma anahtarı tut.
- **Çıktısı paylaşılmaya güvenli bir doğrulayıcı:** yalnız sayılar ve evet/hayır yanıtları; herhangi bir başarısızlıkta ya da atlanan denetimde çıkış 1.
- **Görsel inceleme için ekran görüntüsü bütçesi:** önce günlükleri oku, sonra temas sayfalarını, sonra tur başına en çok ~12 tam kare; gerisini alt ajanlara böl.

## 8. Değerlendirilip dışarıda bırakılanlar

| Aday | Neden burada değil |
|---|---|
| E-postaya yanıt veren bir LLM için tipli, iki katmanlı bir koruma | Bir ajan ekibini değil, bir uygulamayı korur. Fikir (model çıktısı bağımsız bir kod denetimi olmadan asla eyleme geçmez) özünde §1'de var. |
| Claude Code otomatik mod güven ayarları | Kişisel, araca özgü ve sık değişiyor; taşınabilir kısmını `guard.py` karşılıyor. |
| Dağıtım el kitabı (yedek, aşamalı yayın) | Her projenin kendi belgelerine ait. |
| Hassas dini içerik için kaynak kapısı | Alana özgü. |
| Makineyi yeniden kurma el kitabı | Kişisel kurulum, ekip protokolü değil. |
| Uyanık tutma betiği, taşınan şeritler için yönlendirme dosyaları | Kural gerektirmeyecek kadar küçük. |
| "Yalnız iki model, kendiliğinden çalışan inceleme kancası yok" | Tek bir projenin tercihi ve `guard.py`'yi göndermekle çelişiyor. |
