{{uretildi}}
# {{ajan_ad}} şeridi (betik işçi)

Bu şerit bir sohbet ajanı değil, `araclar/haiku-isci.py` betiğidir ({{ajan_model}}, {{ajan_kota}}). Kuyruğa 60 saniyede bir bakar: `istek/`'teki isteği ve `- Ek: <yol>` satırlarındaki dosyaları modele gönderir, yanıtı `sonuc/<kimlik>.SONUC.md`'ye yazar, isteği `arsiv/`'e taşır, `GUNLUK.md`'ye satır ekler. Sonucu diğerleri gibi {{koordinator_ad}} denetler.

## Uygun işler

{{isler}}

## Başlatma

```
python {{haiku_isci}} --ayar {{ayar}} --serit {{serit}}          # sürekli döngü
python {{haiku_isci}} --ayar {{ayar}} --serit {{serit}} --kuru   # API'ye gitmeden dene
```

## Kurallar

- **Yetki:** yalnız okur ve metin üretir. Dosya değiştirmez, git ve tarayıcı yok. Ekler yalnız `{{depo}}` ve `{{kanal}}` altından okunur (en çok ~300 bin karakter).
- **Bütçe:** `butce.json`; tavan **{{butce}} $**. Tavana gelince yeni istek almaz, nabza `limit butce` yazar.
- **Anahtar:** yalnız `KANAL_ISCI_KEY` ortam değişkeni (Windows: `araclar/anahtar-gir.ps1`; Mac/Linux: kabuk profiline `export`). Dosyaya, isteğe ya da sohbete yazılmaz. `ANTHROPIC_API_KEY` adı bilerek kullanılmaz: o ad ortamda durursa Claude Code da abonelik yerine API'den ücretlenebilir.
- **İstek biçimi:** README'deki biçim; ek dosyalar için ayrı satırlar: `- Ek: /tam/yol/dosya.md`.
