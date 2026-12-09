#!/usr/bin/env python3
"""KANAL aracı: topografi.toml'dan iş kanalını kurar ve işletir.

Yalnız Python standart kütüphanesi (3.11+). Windows, macOS ve Linux'ta çalışır.

  python araclar/kanal.py kur      [--ayar topografi.toml] [--yenile] [--kuru]
  python araclar/kanal.py durum    [--ayar …]
  python araclar/kanal.py istek    --serit codex --ad kisa-ad --baslik "Başlık" [--gonderen claude] [--oncelik acil] [--on-kosul <kimlik>]
  python araclar/kanal.py bekle    [--id <kimlik> …] [--serit …] [--saat 12]
  python araclar/kanal.py kilit    durum | al --ajan codex --kimlik <kimlik> | birak --ajan codex

kur      Klasörleri, README'yi, her şeridin TALIMAT.md'sini ve başlatma metinlerini üretir.
         Var olan dosyanın üzerine yazmaz. --yenile: yalnız hâlâ "üretildi" işareti taşıyan
         dosyaları ayara göre yeniden üretir (elle düzenlediğin dosyadan işareti silersen korunur).
         GUNLUK.md, devir.md, nabiz.txt ve istek/sonuç klasörlerine asla dokunmaz.
durum    Her şeridin nabzını, kuyruğunu ve kilidi tablo olarak gösterir.
istek    Doğru kimlikle boş bir istek dosyası açar ve günlüğe "istek" satırı ekler.
bekle    Koordinatörün izleyicisi. Yeni sonuç gelince (çıkış 0), bir ajanın nabzı durunca (2)
         ya da süre dolunca (1) çıkar.
kilit    Paylaşılan ağır kaynağın kilidi: al (kaynak boşsa kilidi yazar, değilse çıkış 1), birak, durum.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import pathlib
import re
import subprocess
import sys
import time
import tomllib

KOK = pathlib.Path(__file__).resolve().parent.parent
SABLON = KOK / "sablon"
VARSAYILAN_AYAR = KOK / "topografi.toml"
URETILDI = ("<!-- topografi.toml'dan üretildi · elle düzenlersen bu satırı sil; "
            "yoksa `kanal.py kur --yenile` dosyayı ayara göre yeniden yazar -->")
TURLER = {
    "uygulayici": "uygulayıcı",
    "salt-okuma": "salt okuma",
    "arastirma": "araştırma",
    "betik": "betik işçi",
}
SERIT_KLASORLERI = ("istek", "isleniyor", "sonuc", "arsiv")


# ─────────────────────────────── ayar ────────────────────────────────

class AyarHatasi(Exception):
    pass


def P(p) -> str:
    """Belgelerde yol: her işletim sisteminde ileri eğik çizgi (Windows da kabul eder)."""
    return pathlib.Path(p).as_posix()


def yol(s: str) -> pathlib.Path:
    s = os.path.expandvars(os.path.expanduser(s))
    if os.name == "nt":  # Git Bash biçimi: /c/Users/... → C:/Users/...
        s = re.sub(r"^/([a-zA-Z])/", lambda m: m.group(1).upper() + ":/", s)
    return pathlib.Path(s).resolve()


def ayar_oku(dosya: pathlib.Path) -> dict:
    if not dosya.exists():
        raise AyarHatasi(f"Ayar dosyası yok: {dosya}\n"
                         f"Başlangıç için depodaki topografi.toml'u kopyala ya da --ayar ile bir örnek ver "
                         f"(ornekler/iki-ajan.toml, ornekler/bes-ajan.toml).")
    with open(dosya, "rb") as f:
        try:
            a = tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise AyarHatasi(f"{dosya} okunamadı: {e}") from None
    a["_dosya"] = dosya.resolve()
    dogrula(a)
    return a


def dogrula(a: dict) -> None:
    hatalar = []
    for bolum, alanlar in {"proje": ("ad", "depo", "kanal"), "koordinator": ("ad",)}.items():
        if bolum not in a:
            hatalar.append(f"[{bolum}] bölümü yok")
            continue
        for alan in alanlar:
            if not str(a[bolum].get(alan, "")).strip():
                hatalar.append(f"[{bolum}] {alan} boş")
    ajanlar = a.get("ajan", [])
    if not ajanlar:
        hatalar.append("En az bir [[ajan]] gerekli")
    goruldu = set()
    for i, j in enumerate(ajanlar, 1):
        ad = j.get("ad") or f"#{i}"
        s = j.get("serit", "")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", s):
            hatalar.append(f"ajan {ad}: serit yalnız küçük harf, rakam ve tire olabilir ('{s}')")
        if s in goruldu or s == "koordinator":
            hatalar.append(f"ajan {ad}: serit '{s}' kullanılamaz (tekrar ya da ayrılmış ad)")
        goruldu.add(s)
        if j.get("tur") not in TURLER:
            hatalar.append(f"ajan {ad}: tur şunlardan biri olmalı: {', '.join(TURLER)}")
    if hatalar:
        raise AyarHatasi("Ayar dosyasında sorun var:\n  - " + "\n  - ".join(hatalar))


def kurallar(a: dict) -> dict:
    k = {"kota_esigi": 90, "kuyruk_siniri": 2, "nabiz_dk": 30, "baglam_esigi": 35, "baglam_siniri": 40,
         "yer_tutucu_eposta": "ajan@example.org", "test_komutu": "", "kirmizi_cizgiler": [],
         "dokunulmaz_dosyalar": []}
    k.update(a.get("kurallar", {}))
    k["kilit"] = {"etkin": False, "kaynak": "", "surec_deseni": ""} | k.get("kilit", {})
    return k


def kanal_yolu(a: dict) -> pathlib.Path:
    return yol(a["proje"]["kanal"])


# ────────────────────────────── şablon ───────────────────────────────

def doldur(metin: str, d: dict, kirp: bool = True) -> str:
    def degis(m: re.Match) -> str:
        anahtar = m.group(1)
        if anahtar not in d:
            raise KeyError(f"Şablonda bilinmeyen alan: {{{{{anahtar}}}}}")
        return str(d[anahtar])
    metin = re.sub(r"\{\{(\w+)\}\}", degis, metin)
    if not kirp:
        return metin
    return re.sub(r"\n{3,}", "\n\n", metin).strip() + "\n"


def madde(liste, bos="- (yok)") -> str:
    return "\n".join(f"- {x}" for x in liste) if liste else bos


def tur_parcalari(tur: str) -> dict:
    """sablon/talimat/<tur>.md: 'rol:' satırı, 'dongu:' bloğu, 'kurallar:' bloğu."""
    metin = (SABLON / "talimat" / f"{tur}.md").read_text(encoding="utf-8")
    m = re.match(r"rol:\s*(.+?)\ndongu:\n(.*?)\nkurallar:\n(.*)", metin, re.S)
    if not m:
        raise AyarHatasi(f"sablon/talimat/{tur}.md biçimi bozuk")
    return {"rol": m.group(1).strip(), "dongu": m.group(2).rstrip(), "kurallar": m.group(3).strip()}


def ortak_degerler(a: dict) -> dict:
    p, c, k = a["proje"], a["koordinator"], kurallar(a)
    kanal = kanal_yolu(a)
    kilit = k["kilit"]
    if kilit["etkin"]:
        kilit_kurali = (f"- **Kilit ({kilit['kaynak']}):** başlatmadan önce `python {P(KOK / 'araclar' / 'kanal.py')} kilit al "
                        f"--ayar {P(a['_dosya'])} --ajan {{AJAN}} --kimlik <kimlik>` çalıştır; çıkış 0 değilse "
                        f"dakikada bir yeniden dene. İş bitince `kilit birak --ajan {{AJAN}}`. Elle: `{P(kanal / 'KILIT.txt')}` yok ve "
                        f"`{kilit['surec_deseni']}` ile eşleşen süreç yokken başla. **Başkasının sürecini asla kapatma.**")
    else:
        kilit_kurali = ""
    dokunulmaz = ""
    if k["dokunulmaz_dosyalar"]:
        dokunulmaz = ("- **Dokunulmaz dosyalar** (işin başında ve sonunda SHA256 karşılaştır, değişmemeli): "
                      + ", ".join(f"`{x}`" for x in k["dokunulmaz_dosyalar"]))
    return {
        "uretildi": URETILDI,
        "proje_ad": p["ad"], "proje_aciklama": p.get("aciklama", ""),
        "depo": P(yol(p["depo"])), "kanal": P(kanal),
        "koordinator_ad": c["ad"], "koordinator_arac": c.get("arac", ""),
        "kota_esigi": k["kota_esigi"], "kuyruk_siniri": k["kuyruk_siniri"], "nabiz_dk": k["nabiz_dk"],
        "baglam_esigi": k["baglam_esigi"], "baglam_siniri": k["baglam_siniri"],
        "yer_tutucu_eposta": k["yer_tutucu_eposta"],
        "test_komutu": k["test_komutu"] or "(test komutu tanımlı değil)",
        "kirmizi_cizgiler": madde(k["kirmizi_cizgiler"]),
        "kilit_kurali": kilit_kurali, "dokunulmaz": dokunulmaz,
        "kanal_py": P(KOK / "araclar" / "kanal.py"), "haiku_isci": P(KOK / "araclar" / "haiku-isci.py"),
        "ayar": P(a["_dosya"]),
    }


def kanal_agaci(a: dict) -> str:
    satirlar = [f"{kanal_yolu(a).name}/",
                "  README.md          bu dosya",
                "  GUNLUK.md          ortak günlük: yalnız sona eklenir, silinmez"]
    if kurallar(a)["kilit"]["etkin"]:
        satirlar.append("  KILIT.txt          paylaşılan kaynağın kilidi (yoksa serbest)")
    satirlar.append("  koordinator/       devir.md · BASLAT.md")
    for j in a["ajan"]:
        ek = {"salt-okuma": " taslak/", "betik": " butce.json"}.get(j["tur"], "")
        satirlar.append(f"  {j['serit'] + '/':<18} TALIMAT.md nabiz.txt istek/ isleniyor/ sonuc/ arsiv/{ek}")
    if any(j["tur"] == "arastirma" for j in a["ajan"]):
        satirlar.append("  kaynak/            araştırma şeridinin indirdiği açık lisanslı dosyalar")
    return "\n".join(satirlar)


def rol_tablosu(a: dict) -> str:
    c = a["koordinator"]
    alt = f" · alt ajanlar: {c['alt_ajanlar']}" if c.get("alt_ajanlar") else ""
    satirlar = [f"| **{c['ad']}** (koordinatör) | {c.get('arac', '')} · {c.get('model', '')} | {c.get('kota', '')} | "
                f"İşi böler, istek yazar, her sonucu denetler (KABUL / DÜZELT), son karar{alt} | `koordinator/` |"]
    for j in a["ajan"]:
        isler = "; ".join(j.get("isler", [])) or TURLER[j["tur"]]
        satirlar.append(f"| **{j['ad']}** ({TURLER[j['tur']]}) | {j.get('arac', '')} · {j.get('model', '')} | "
                        f"{j.get('kota', '')} | {isler} | `{j['serit']}/` |")
    return "\n".join(satirlar)


def ajan_degerleri(a: dict, j: dict, o: dict) -> dict:
    kanal = kanal_yolu(a)
    d = dict(o)
    d.update({
        "ajan_ad": j["ad"], "ajan_arac": j.get("arac", ""), "ajan_model": j.get("model", ""),
        "ajan_kota": j.get("kota", ""), "serit": j["serit"], "serit_yolu": P(kanal / j["serit"]),
        "isler": madde(j.get("isler", [])), "bekleme_dk": j.get("bekleme_dk", 5),
        "butce": j.get("butce_tavani_usd", 20),
    })
    wt = a["koordinator"].get("worktree", "")
    d["kilit_kurali"] = o["kilit_kurali"].replace("{AJAN}", j["serit"])
    d["worktree_kurali"] = (f"- `{P(yol(wt))}` {a['koordinator']['ad']}'un çalışma ağacıdır; oraya yazma."
                            if wt else "")
    ek = j.get("ek_kurallar", [])
    d["ek_kurallar"] = ("\n## Bu şeride özel kurallar\n\n" + madde(ek)) if ek else ""
    if j["tur"] != "betik":
        t = tur_parcalari(j["tur"])
        d["tur_rol"] = t["rol"]
        d["tur_dongu"] = doldur(t["dongu"], d, kirp=False).rstrip() if t["dongu"].strip() else ""
        d["tur_kurallari"] = "\n" + doldur(t["kurallar"], d)
    else:
        d["tur_rol"] = "betik işçisi"
    return d


def uret(a: dict) -> dict[pathlib.Path, str]:
    """Üretilecek dosyalar: {yol: içerik}. Yalnız işaretli (yeniden üretilebilir) olanlar + ilk kurulumluklar."""
    kanal = kanal_yolu(a)
    o = ortak_degerler(a)
    o["rol_tablosu"] = rol_tablosu(a)
    o["kanal_agaci"] = kanal_agaci(a)
    sablon = lambda ad: (SABLON / ad).read_text(encoding="utf-8")
    c = a["koordinator"]
    o["alt_ajan_cumlesi"] = f" (alt ajanlar: {c['alt_ajanlar']})" if c.get("alt_ajanlar") else ""
    o["seritler"] = ", ".join(f"{j['serit']}: {j['ad']}" for j in a["ajan"])

    genel = o | {"kilit_kurali": o["kilit_kurali"].replace("{AJAN}", "<şerit>")}
    dosyalar = {
        kanal / "README.md": doldur(sablon("kanal-README.md"), genel),
        kanal / "koordinator" / "BASLAT.md": doldur(sablon("baslatma/koordinator.md"), o),
        kanal / "GUNLUK.md": "# Kanal günlüğü (yalnız sona eklenir, silinmez)\n\n"
                             f"- {simdi()} · {c['ad']} · kanal kuruldu\n",
        kanal / "koordinator" / "devir.md": doldur(sablon("devir.md"), o),
    }
    for j in a["ajan"]:
        d = ajan_degerleri(a, j, o)
        s = kanal / j["serit"]
        if j["tur"] == "betik":
            dosyalar[s / "TALIMAT.md"] = doldur(sablon("talimat/betik.md"), d)
        else:
            dosyalar[s / "TALIMAT.md"] = doldur(sablon("talimat/ortak.md"), d)
            dosyalar[s / "BASLAT.md"] = doldur(sablon("baslatma/serit.md"), d)
        dosyalar[s / "nabiz.txt"] = f"{simdi()} henuz baslamadi\n"
    return dosyalar


def klasorler(a: dict) -> list[pathlib.Path]:
    kanal = kanal_yolu(a)
    out = [kanal / "koordinator"]
    for j in a["ajan"]:
        out += [kanal / j["serit"] / d for d in SERIT_KLASORLERI]
        if j["tur"] == "salt-okuma":
            out.append(kanal / j["serit"] / "taslak")
        if j["tur"] == "arastirma":
            out.append(kanal / "kaynak")
    return out


# ───────────────────────────── yardımcılar ───────────────────────────

def simdi() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def oku(p: pathlib.Path) -> str:
    try:
        return p.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return ""


def gunluge_ekle(kanal: pathlib.Path, satir: str) -> None:
    with open(kanal / "GUNLUK.md", "a", encoding="utf-8") as f:
        f.write(f"- {simdi()} · {satir}\n")


def surecler() -> list[str]:
    try:
        if os.name == "nt":
            cikti = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True,
                                   errors="replace", check=True).stdout
            return [satir.split('","')[0].strip('"') for satir in cikti.splitlines() if satir]
        cikti = subprocess.run(["ps", "-A", "-o", "comm="], capture_output=True, text=True, check=True).stdout
        return [pathlib.Path(s.strip()).name for s in cikti.splitlines() if s.strip()]
    except (OSError, subprocess.CalledProcessError):
        return []


# ────────────────────────────── komutlar ─────────────────────────────

def k_kur(a: dict, arg) -> int:
    kanal = kanal_yolu(a)
    yeniden_uretilebilir = lambda p: oku(p).startswith(URETILDI)
    print(f"Kanal: {kanal}\n")
    for k in klasorler(a):
        if not k.exists():
            print(f"  klasör   {k.relative_to(kanal.parent)}")
            if not arg.kuru:
                k.mkdir(parents=True, exist_ok=True)
    for p, icerik in uret(a).items():
        ad = p.relative_to(kanal.parent)
        if not p.exists():
            durum = "kuruldu "
        elif arg.yenile and yeniden_uretilebilir(p):
            if oku(p) == icerik:
                continue
            durum = "yenilendi"
        else:
            print(f"  atlandı  {ad}" + ("" if not arg.yenile else "  (elle düzenlenmiş ya da korunuyor)"))
            continue
        print(f"  {durum} {ad}")
        if not arg.kuru:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(icerik, encoding="utf-8")
    uyar = [str(x) for x in (a["proje"].get("aciklama", ""), kurallar(a)["test_komutu"],
                             *kurallar(a)["kirmizi_cizgiler"]) if "<" in str(x) and ">" in str(x)]
    if uyar:
        print("\nUyarı: ayarda doldurulmamış yer tutucular var:\n  - " + "\n  - ".join(uyar))
    print("\nSıradaki adımlar:"
          f"\n  1. Koordinatör oturumuna  {kanal / 'koordinator' / 'BASLAT.md'}  içindeki metni ver."
          f"\n  2. Her ajana kendi şeridindeki BASLAT.md metnini ver."
          + "".join(f"\n     · {j['ad']}: {kanal / j['serit'] / 'BASLAT.md'}" for j in a["ajan"] if j["tur"] != "betik")
          + "".join(f"\n  3. Betik işçiyi başlat: python {KOK / 'araclar' / 'haiku-isci.py'} --ayar {a['_dosya']} "
                    f"--serit {j['serit']}" for j in a["ajan"] if j["tur"] == "betik")
          + f"\n  Durum: python {KOK / 'araclar' / 'kanal.py'} durum --ayar {a['_dosya']}")
    return 0


def k_durum(a: dict, arg) -> int:
    kanal = kanal_yolu(a)
    if not kanal.exists():
        print(f"Kanal yok: {kanal}  →  önce: kanal.py kur")
        return 1
    print(f"Kanal: {kanal}\n")
    print(f"{'şerit':<12} {'ajan':<14} {'istek':>5} {'işlen.':>6} {'sonuç':>5}  {'nabız yaşı':>10}  nabız")
    simdi_ = time.time()
    esik = kurallar(a)["nabiz_dk"]
    for j in a["ajan"]:
        s = kanal / j["serit"]
        say = lambda d: len(list((s / d).glob("*.md")))
        nb = s / "nabiz.txt"
        if nb.exists():
            dk = int((simdi_ - nb.stat().st_mtime) // 60)
            metin = oku(nb).strip().splitlines()[0] if oku(nb).strip() else ""
            uyari = " ⚠" if dk > esik and (say("istek") + say("isleniyor")) and not re.search(r"limit|henuz", metin) else ""
            yas = f"{dk} dk{uyari}"
        else:
            yas, metin = "—", "(nabız yok)"
        print(f"{j['serit']:<12} {j['ad']:<14} {say('istek'):>5} {say('isleniyor'):>6} {say('sonuc'):>5}  {yas:>10}  {metin}")
    if kurallar(a)["kilit"]["etkin"]:
        kl = kanal / "KILIT.txt"
        print(f"\nKilit: {oku(kl).strip() if kl.exists() else 'serbest'}")
    return 0


def k_istek(a: dict, arg) -> int:
    kanal = kanal_yolu(a)
    seritler = {j["serit"]: j for j in a["ajan"]}
    if arg.serit not in seritler:
        print(f"Bilinmeyen şerit: {arg.serit} (var olanlar: {', '.join(seritler)})")
        return 1
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", arg.ad):
        print("--ad yalnız küçük harf, rakam ve tire olabilir")
        return 1
    s = kanal / arg.serit
    bekleyen = len(list((s / "istek").glob("*.md")))
    sinir = kurallar(a)["kuyruk_siniri"]
    if bekleyen >= sinir and not arg.zorla:
        print(f"{arg.serit} kuyruğunda zaten {bekleyen} istek var (sınır {sinir}). Yine de açmak için --zorla.")
        return 1
    gonderen = arg.gonderen or a["koordinator"]["ad"].lower()
    kok = f"{dt.datetime.now():%Y%m%d-%H%M}-{gonderen}-{arg.ad}"
    kimlik, n = kok, 2
    while any((s / d / f"{kimlik}.md").exists() for d in SERIT_KLASORLERI):
        kimlik, n = f"{kok}-{n}", n + 1
    koord = a["koordinator"]["ad"]
    bilgi = f"   - Bilgi: {koord}" if gonderen != koord.lower() else ""
    metin = (f"# İSTEK {kimlik} · {arg.baslik}\n"
             f"- Gönderen: {gonderen}   - Alıcı: {seritler[arg.serit]['ad']}{bilgi}   - Öncelik: {arg.oncelik}\n"
             f"- Ön koşul: {arg.on_kosul or 'yok'}\n\n"
             "## Amaç\n\n## Yapılacaklar\n1. \n\n## Kabul ölçütleri\n- \n\n## Sınırlar\n\n"
             "## DOKUNMA LİSTESİ\n- (yok)\n\n## Çıktı\nREADME sonuç biçimi.\n")
    hedef = s / "istek" / f"{kimlik}.md"
    hedef.write_text(metin, encoding="utf-8")
    gunluge_ekle(kanal, f"{gonderen} · {kimlik} · istek → {seritler[arg.serit]['ad']} · {arg.baslik}")
    print(hedef)
    return 0


def k_bekle(a: dict, arg) -> int:
    kanal = kanal_yolu(a)
    seritler = arg.serit or [j["serit"] for j in a["ajan"]]
    esik = kurallar(a)["nabiz_dk"]
    bitis = time.time() + arg.saat * 3600
    onceki = {str(p) for s in seritler for p in (kanal / s / "sonuc").glob("*.SONUC.md")}
    while time.time() < bitis:
        for s in seritler:
            for p in sorted((kanal / s / "sonuc").glob("*.SONUC.md")):
                yeni = (any(p.name.startswith(i) for i in arg.id) if arg.id else str(p) not in onceki)
                if yeni:
                    time.sleep(5)  # ajan yazmayı bitirsin
                    print(f"SONUC [{s}] {p}")
                    print("\n".join(oku(p).splitlines()[:30]))
                    return 0
            nb = kanal / s / "nabiz.txt"
            bekleyen = len(list((kanal / s / "istek").glob("*.md"))) + len(list((kanal / s / "isleniyor").glob("*.md")))
            if nb.exists() and bekleyen and (time.time() - nb.stat().st_mtime) / 60 > esik \
                    and not re.search(r"limit|henuz", oku(nb)):
                print(f"NABIZ YOK [{s}]: son nabız {dt.datetime.fromtimestamp(nb.stat().st_mtime):%Y-%m-%d %H:%M}; "
                      f"bekleyen istek {bekleyen}")
                return 2
        time.sleep(arg.aralik)
    print(f"ZAMAN ASIMI: {arg.saat} saat içinde sonuç yok")
    return 1


def k_kilit(a: dict, arg) -> int:
    kanal = kanal_yolu(a)
    kl = kurallar(a)["kilit"]
    dosya = kanal / "KILIT.txt"
    desen = re.compile(kl["surec_deseni"]) if kl.get("surec_deseni") else None
    calisan = [p for p in surecler() if desen and desen.search(p)] if desen else []
    if arg.islem == "durum":
        print(f"Kilit: {oku(dosya).strip() if dosya.exists() else 'serbest'}")
        print(f"Eşleşen süreç: {', '.join(sorted(set(calisan))) or 'yok'}")
        return 0
    if not arg.ajan:
        print("--ajan gerekli")
        return 1
    if arg.islem == "al":
        if dosya.exists():
            print(f"MEŞGUL: kilit {oku(dosya).strip()}")
            return 1
        if calisan:
            print(f"MEŞGUL: çalışan süreç: {', '.join(sorted(set(calisan)))}")
            return 1
        try:
            with open(dosya, "x", encoding="utf-8") as f:  # yarışa karşı: yalnız yoksa oluştur
                f.write(f"{arg.ajan} · {simdi()} · {arg.kimlik or '-'}\n")
        except FileExistsError:
            print("MEŞGUL: kilidi az önce başkası aldı")
            return 1
        print("ALINDI")
        return 0
    if arg.islem == "birak":
        if not dosya.exists():
            print("Kilit zaten serbest")
            return 0
        sahibi = oku(dosya).split("·")[0].strip()
        if sahibi != arg.ajan and not arg.zorla:
            print(f"Kilit {sahibi} şeridinde; bırakılmadı. (Koordinatör, süreç olmadığını doğruladıysa: --zorla)")
            return 1
        dosya.unlink()
        if sahibi != arg.ajan:
            gunluge_ekle(kanal, f"{arg.ajan} · bayat kilit silindi (sahibi {sahibi}; eşleşen süreç yoktu)")
        print("BIRAKILDI")
        return 0
    return 1


def main() -> int:
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8")
    ana = argparse.ArgumentParser(prog="kanal.py", description=__doc__.split("\n\n")[0])
    ortak = argparse.ArgumentParser(add_help=False)
    ortak.add_argument("--ayar", type=pathlib.Path, default=VARSAYILAN_AYAR, help="ayar dosyası (topografi.toml)")
    alt = ana.add_subparsers(dest="komut", required=True)

    p = alt.add_parser("kur", parents=[ortak], help="kanalı ayara göre kur")
    p.add_argument("--yenile", action="store_true", help="üretilmiş dosyaları ayara göre yeniden yaz")
    p.add_argument("--kuru", action="store_true", help="hiçbir şey yazmadan ne yapılacağını göster")
    alt.add_parser("durum", parents=[ortak], help="şeritlerin durumu")
    p = alt.add_parser("istek", parents=[ortak], help="yeni istek dosyası aç")
    p.add_argument("--serit", required=True)
    p.add_argument("--ad", required=True, help="kısa ad (kimliğin sonu)")
    p.add_argument("--baslik", required=True)
    p.add_argument("--gonderen", help="varsayılan: koordinatör")
    p.add_argument("--oncelik", default="normal", choices=["normal", "acil"])
    p.add_argument("--on-kosul", dest="on_kosul")
    p.add_argument("--zorla", action="store_true", help="kuyruk sınırını aş")
    p = alt.add_parser("bekle", parents=[ortak], help="yeni sonuç ya da duran ajan için bekle")
    p.add_argument("--id", nargs="*", default=[])
    p.add_argument("--serit", nargs="*")
    p.add_argument("--saat", type=float, default=12)
    p.add_argument("--aralik", type=int, default=30, help=argparse.SUPPRESS)
    p = alt.add_parser("kilit", parents=[ortak], help="paylaşılan kaynağın kilidi")
    p.add_argument("islem", choices=["durum", "al", "birak"])
    p.add_argument("--ajan")
    p.add_argument("--kimlik")
    p.add_argument("--zorla", action="store_true")

    arg = ana.parse_args()
    try:
        a = ayar_oku(arg.ayar)
    except AyarHatasi as e:
        print(e, file=sys.stderr)
        return 3
    return {"kur": k_kur, "durum": k_durum, "istek": k_istek, "bekle": k_bekle, "kilit": k_kilit}[arg.komut](a, arg)


if __name__ == "__main__":
    sys.exit(main())
