# Kullanıcı düzeyi MCP'ler

Bunlar proje dosyasında değil, Claude uygulamasının bağlayıcı ve MCP ayarlarında tutulur. Çoğu hesap girişi ister; girişi **kullanıcı** yapar. Ajan yalnız bağlı olup olmadığını denetler ve eksikse kullanıcıya hangi ekrandan ekleyeceğini söyler.

| MCP | Ne için | Not |
|---|---|---|
| Blender | Modelleme, Poly Haven / Sketchfab varlıkları | Blender kurulu olmalı; eklenti bağlantısı Blender tarafında açılır |
| context7 | Güncel kütüphane ve motor belgeleri | Giriş gerektirmez |
| Playwright + yerleşik tarayıcı | Sayfa okuma, web arayüzü denetimi | Uygulamayla birlikte gelir |
| Makale araması | Literatür taraması | Yalnız sayı, sayfa, künye alınır; metin kopyalanmaz |
| Bulut depolama bağlayıcısı | Büyük kaynak klasörleri | Giriş kullanıcıda |
| Zamanlanmış görevler | Limit sıfırlanınca devam, ardıl oturum | Uygulamayla birlikte gelir |

**Bilerek kurulmayanlar:** GitHub MCP (`gh` yeterli), ücretli ses üretim MCP'leri, API anahtarı isteyen ses kütüphaneleri, olgunlaşmamış dil sunucusu MCP'leri, kullanılmayan kaynak yöneticileri.
