# Örnek: bir DÜZELT döngüsü

Gerçek bir olaydan kısaltılmıştır (yollar ve kişisel bilgiler çıkarıldı). Koordinatör, araştırmacının "BİTTİ" dediği bir işi denetlerken iki sorun bulur: raporda geçmeyen bir dosya ve bir API sorgusuna konmuş kişisel e-posta adresi.

Olay Türkçe bir kanalda (`language = "tr"`) geçti; bu yüzden klasör ve dosya adları Türkçe: `kaynak/`, `TALIMAT.md`, `.SONUC.md`. İngilizce kanalda karşılıkları `sources/`, `INSTRUCTIONS.md`, `.RESULT.md`. Biçimlerin tamamı: [`KANAL-PROTOKOLU.md`](../KANAL-PROTOKOLU.md).

---

## 1. Koordinatörün denetimi (günlük)

```
- 2026-11-28 22:54 · Claude · 20261128-2240-claude-eksik-makaleler · KABUL (kaynak kısmı; 2 künye Crossref'te
  doğrulandı) + DÜZELT → 20261128-2310-claude-duzelt-kaynak (raporda olmayan bir PDF; sorguda kişisel e-posta)
```

## 2. Düzeltme isteği

```markdown
# İSTEK 20261128-2310-claude-duzelt-kaynak · Denetim düzeltmesi: bildirilmeyen dosya ve gizlilik
- Gönderen: Claude          - Alıcı: Hidrojen
- Öncelik: acil

## Amaç
20261128-2240-claude-eksik-makaleler denetiminde iki sorun çıktı. Kaynak bulma işi KABUL; bu iki madde düzeltilecek.

## Yapılacaklar
1. `kaynak/M8_Kunz_2007.pdf` raporunda geçmiyor. Bu dosya nedir (künye, DOI), nereden indirildi (tam URL),
   lisansı / erişim durumu ne?
   - Yasal açık erişim kaynağındansa raporla, dosya kalsın.
   - Değilse ya da belirsizse dosyayı sil ve raporda yaz.
2. Gizlilik: raporundaki API bağlantılarında `?email=` parametresine kişisel bir adres konmuş. Bundan sonra
   TALIMAT.md'deki yeni gizlilik kuralına uy (yer tutucu adres). Bu adresi nereden aldığını yaz.

## Kabul ölçütleri
- PDF için künye + kaynak URL + lisans yazıldı; ya da dosya silindi ve bu yazıldı
- Gizlilik kuralının okunduğu ve adresin kaynağı yazıldı

## Çıktı
README sonuç biçimi.
```

## 3. Ajanın sonucu (kısaltılmış)

```markdown
# SONUÇ 20261128-2310-claude-duzelt-kaynak · BİTTİ
- Başlangıç / bitiş: 22:56 / 22:59

## Yapılanlar
1. PDF bir üniversitenin açık erişim tez deposundaki doktora tezi (DOI 10.5282/edoc.7939).
   Uzak dosya ile yerel dosya birebir aynı (bayt sayısı ve SHA256 eşleşiyor). İlk raporda klasör yeniden
   listelenmediği için atlanmıştı. Dosya kaldı.
2. Gizlilik kuralı okundu; adresin kaynağı yazıldı; bundan sonraki sorgularda yer tutucu kullanılıyor.

## Öz denetim
- PDF için künye + URL + lisans ✔ (depo kayıt sayfası, SHA256)
- Gizlilik kuralı ve adresin kaynağı ✔
```

## 4. Koordinatörün kararı

Koordinatör rapora güvenmez; dosyayı depodan kendisi indirip karşılaştırır:

```
- 2026-11-28 23:00 · Claude · 20261128-2310-claude-duzelt-kaynak · KABUL · PDF açık erişim depo kaydıyla birebir
  (bayt ve SHA256 aynı; Claude kendi isteğiyle doğruladı); gizlilik kuralı uygulandı.
```

## Bu olaydan doğan kalıcı kurallar

- `kaynak/`'a inen **her** dosya raporda adı, URL'si ve lisansıyla geçer; raporda olmayan dosya bırakılmaz.
- Kullanıcının kişisel bilgisi hiçbir dış isteğe konmaz; e-posta isteyen API'lerde yer tutucu adres kullanılır (ayarda `placeholder_email`).

Bugünkü sonuç biçiminde ajanın raporunda bir de **Doğrulanmayanlar** bölümü olurdu (ör. "yalnız bu PDF'i karşılaştırdım; klasördeki öteki dosyaları yeniden denetlemedim"). Kuralların gerekçeli listesi: [`SAHA-NOTLARI.md`](../SAHA-NOTLARI.md).
