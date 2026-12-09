{{generated}}
# {{agent_name}} şeridi (betik işçi)

Bu şerit bir sohbet ajanı değil, `tools/api-worker.py` betiğidir ({{agent_model}}, {{agent_quota}}). Kuyruğa 60 saniyede bir bakar: `istek/`'teki isteği ve `- Ek: <yol>` satırlarındaki dosyaları modele gönderir, yanıtı `sonuc/<kimlik>.SONUC.md`'ye yazar, isteği `arsiv/`'e taşır, `GUNLUK.md`'ye satır ekler. Sonucu diğerleri gibi {{coordinator_name}} denetler.

## Uygun işler

{{tasks}}

## Başlatma

```
python {{api_worker}} --config {{config}} --lane {{lane}}          # sürekli döngü
python {{api_worker}} --config {{config}} --lane {{lane}} --dry-run   # API'ye gitmeden dene
```

## Kurallar

- **Yetki:** yalnız okur ve metin üretir. Dosya değiştirmez, git ve tarayıcı yok. Ekler yalnız `{{repo}}` ve `{{channel}}` altından okunur (en çok ~300 bin karakter).
- **Bütçe:** `butce.json`; tavan **{{budget}} $**. Tavana gelince yeni istek almaz, nabza `limit budget` yazar.
- **Anahtar:** yalnız `CHANNEL_WORKER_KEY` ortam değişkeni (Windows: `tools/set-key.ps1`; Mac/Linux: kabuk profiline `export`). Dosyaya, isteğe ya da sohbete yazılmaz. `ANTHROPIC_API_KEY` adı bilerek kullanılmaz: o ad ortamda durursa Claude Code da abonelik yerine API'den ücretlenebilir.
- **İstek biçimi:** README'deki biçim; ek dosyalar için ayrı satırlar: `- Ek: /tam/yol/dosya.md`.
