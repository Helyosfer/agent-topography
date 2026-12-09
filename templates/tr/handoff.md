# {{coordinator_name}} devir notu

Yeni oturum buradan başlar. Bu dosyayı {{coordinator_name}} tutar; `channel.py setup --refresh` buna dokunmaz.
0. bölüm bir günlüktür (tarihli kayıtlar, en yeni üstte, düzenlenmez). Öteki bölümler güncel durumdur, yerinde güncellenir.

**Devralan oturum buradaki hiçbir şeye kontrol etmeden güvenmez:** tam testi koştur ({{test_command}}) ve aşağıda iddia edilen çıktıların gerçekten var olduğunu doğrula.

## 0. Devir kayıtları (en yeni üstte)

```
### YYYY-AA-GG SS:DD · <kimden> → <kime>
- Paket / adım:
- Biten:
- Yarım kalan (dosya + durum):     ← commit'lenmemiş bir şey varsa yaz: GERİ ALMAYIN, TEMİZLEMEYİN
- Değişen dosyalar:
- Testler (aşama başına sonuç):
- Bu tur kullanıcı kararları:
- Sıradaki adım:
```

## 1. Kurallar (sabit; her alt ajana aynen verilir)

{{red_lines}}
- Commit: yalnız açık yollarla; ardından push.
- Her paketten sonra `GUNLUK.md`'ye satır.

## 2. Araçlar (çalıştığı kanıtlanmış komutlar)

- Tam test: `{{test_command}}`

## 3. Sıradaki paketler (öncelik sırasıyla)

1. …

## 4. Kullanıcıyı bekleyenler (hiçbir ajan yapmaz)

- Kararlar: …
- Yalnız kullanıcının atabileceği adımlar (giriş, ödeme, masaüstü tıklaması, silme, sistem ayarı): …

## 5. Denenip vazgeçilenler (yeniden önerme)

- YYYY-AA-GG · ne · neden bırakıldı
