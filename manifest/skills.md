# Skill listesi

Skill kaynakları bu depoda tutulmaz (üçüncü taraf içerik içerebilir). Burası **hangi skill'lerin kullanıldığını** ve **nereden geldiğini** söyler.

## Eklentilerle gelenler ([`claude-plugins.json`](claude-plugins.json))

| Eklenti | İçerdiği |
|---|---|
| `superpowers` | Süreç skill'leri: brainstorming, plan yazma, test önce, sistematik hata ayıklama, kod inceleme, doğrulama |
| `antislop` | Yapay zekâ kokan yazı ve arayüz temizliği |
| `tavily`, `exa`, `youdotcom-agent-skills` | Web araması ve araştırma |

## Ayrıca kurulması gerekenler

| Skill | Kaynak | Not |
|---|---|---|
| `graphify` | Python paketi `graphifyy` (`uv tool install graphifyy`; adı doğrula) | Kurulumdan sonra `~/.claude/skills/graphify/` altında olduğunu doğrula. Çıktısı (`graphify-out/`) commit'e girmez |

## Projeyle gelenler (örnek)

Projeye özel skill'ler projenin kendi `.claude/skills/` klasöründe durur ve repoyla gelir. Bu düzendeki örnek:

| Skill | Ne için |
|---|---|
| `oyuncu-gozu` | Bir paket dizisi bitince oyunu ilk kez oynayan gözüyle değerlendirir (bot oynanış izi, hedefli kareler, UX kontrol listesi); bulguları önem ve kanıtla yazar, kod değiştirmez. Kırmızı çizgileri her yeni oturuma aynen taşır |

## Kaynağı bilinmeyenler

Kullanıcının makinesinde kurulu ama kaynağı bu depoda kayıtlı olmayan skill'leri **tahminle kurma**; kullanıcıya sor ya da eski makineden kopyalamasını iste (`~/.claude/skills/<ad>`).
