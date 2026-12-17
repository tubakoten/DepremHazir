"""
Kuş uçuşu vs yürüme mesafesi ölçümü (#21 devamı).

Her pilot mahalle merkezinden (39) kuş uçuşu en yakın 5 toplanma alanına:
  - kuş uçuşu mesafe (haversine) — bugünkü sıralama ölçütü
  - yürüme mesafesi — backend/yuruyus.py ile AYNI ağ ve aynı "en yakın düğüme yapıştırma" kuralı
Sorular:
  1. Kuş uçuşu birincisi ile yürüme birincisi kaç mahallede farklı?
  2. Yürüme mesafesi kuş uçuşunun ortalama kaç katı?
  3. En uç örnekler hangileri?
Ayrıca: gerçek yürüme birincisi kuş uçuşu ilk 5'in dışında kalıyor mu? (5 aday yetiyor mu?)

Karar kuralı (sonuçlardan ÖNCE yazıldı):
  Birinci alan en az KARAR_MIN_MAHALLE mahallede değişiyorsa VE bu mahallelerde kuş uçuşu birincisine yürümek
  yürüme birincisine göre ortalama en az KARAR_MIN_FAZLA_M fazla ise → liste yürüme mesafesine göre sıralanmalı.

Yürüme mesafesi iki türlü raporlanır:
  - ağ: yalnızca yaya ağı üzerindeki yol (bugün /rota/yuru'nun `yuruyusM` olarak döndürdüğü)
  - kapıdan kapıya: başlangıç → en yakın ağ düğümü + ağ + hedef düğüm → alan (kuş uçuşu ile karşılaştırma için)

Kullanım (repo kökü; data/processed/yuruyus_agi.graphml gerekli → data/scripts/yuruyus_agi.py):
    python data/scripts/rota_olcumu.py
Çıktı: data/processed/rota_olcumu.md, data/processed/rota_olcumu.csv
"""

import csv
import statistics as st
import sys
from pathlib import Path

import networkx as nx

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "backend"))

import veri  # noqa: E402
import yuruyus  # noqa: E402

ADAY = 5  # her mahalle için kuş uçuşu en yakın kaç alan
KESIM_M = 8000  # Dijkstra'yı bu ağ mesafesinde kes (pilot ilçeler için fazlasıyla yeter)
KARAR_MIN_MAHALLE = 4  # 39 mahallenin ~%10'u
KARAR_MIN_FAZLA_M = 100
KISA_KUS_M = 100  # oran hesabında bu kadar yakın alanlar ayrıca gösterilir (küçük payda oranı şişirir)

CIKTI_MD = KOK / "data" / "processed" / "rota_olcumu.md"
CIKTI_CSV = KOK / "data" / "processed" / "rota_olcumu.csv"


def kus(a, b) -> float:
    return yuruyus._mesafe(a.latitude, a.longitude, b.latitude, b.longitude)


def olc():
    d = veri.yukle()
    if not yuruyus.yukle():
        sys.exit("Yürüme ağı yok: önce `python data/scripts/yuruyus_agi.py` çalıştırın.")
    ag = yuruyus._AG
    G = ag.G
    alanlar = [a for a in d.toplanma if a.konum]
    # Her alanın ağ düğümü bir kez bulunur (backend'deki kuralla aynı)
    hedef = {a.id: yuruyus._en_yakin_dugum(ag, a.konum.latitude, a.konum.longitude) for a in alanlar}

    satirlar, mahalleler = [], []
    pilot = [m for m in d.mahalleler.values() if m.merkez is not None]
    for m in sorted(pilot, key=lambda m: (m.ilceId, m.ad)):
        s, ds = yuruyus._en_yakin_dugum(ag, m.merkez.latitude, m.merkez.longitude)
        ag_mes = nx.single_source_dijkstra_path_length(G, s, cutoff=KESIM_M, weight="length")

        def yuru(a):
            t, dt = hedef[a.id]
            if s != t and t not in ag_mes:
                return None, None, dt
            if dt > yuruyus.EN_FAZLA_BAGLANTI_M or ds > yuruyus.EN_FAZLA_BAGLANTI_M:
                return None, None, dt
            n = ag_mes.get(t, 0.0)
            return n, ds + n + dt, dt

        kus_sirali = sorted(alanlar, key=lambda a: kus(m.merkez, a.konum))
        adaylar = kus_sirali[:ADAY]
        kayit = []
        for sira, a in enumerate(adaylar, 1):
            n, kk, dt = yuru(a)
            kayit.append(
                dict(
                    ilce=m.ilceId, mahalle=m.ad, mahalle_id=m.id, kus_sira=sira, alan_id=a.id, alan=a.ad,
                    alan_mahalle=a.mahalleAd, kus_m=round(kus(m.merkez, a.konum)),
                    yuru_ag_m=None if n is None else round(n), yuru_kapi_m=None if kk is None else round(kk),
                    baslangic_baglanti_m=round(ds), hedef_baglanti_m=round(dt),
                )
            )
        ulasilir = [k for k in kayit if k["yuru_kapi_m"] is not None]
        for k in sorted(ulasilir, key=lambda k: k["yuru_kapi_m"]):
            k["yuru_sira"] = sorted(ulasilir, key=lambda x: x["yuru_kapi_m"]).index(k) + 1
        for k in kayit:
            k.setdefault("yuru_sira", None)
        satirlar.extend(kayit)

        # Gerçek yürüme birincisi: tüm alanlar arasında (5 aday yetiyor mu?)
        tum = [(yuru(a)[1], a) for a in kus_sirali[:60]]
        tum = [(x, a) for x, a in tum if x is not None]
        gercek_x, gercek = min(tum, key=lambda t: t[0])
        gercek_kus_sira = kus_sirali.index(gercek) + 1

        kus1 = kayit[0]
        yuru1 = min(ulasilir, key=lambda k: k["yuru_kapi_m"]) if ulasilir else None
        mahalleler.append(
            dict(
                mahalle=m.ad, ilce=m.ilceId, kus1=kus1, yuru1=yuru1,
                farkli=bool(yuru1) and yuru1["alan_id"] != kus1["alan_id"],
                fazla_m=(kus1["yuru_kapi_m"] - yuru1["yuru_kapi_m"])
                if yuru1 and kus1["yuru_kapi_m"] is not None else None,
                gercek=gercek, gercek_x=round(gercek_x), gercek_kus_sira=gercek_kus_sira,
                gercek_kus_m=round(kus(m.merkez, gercek.konum)),
                baslangic_baglanti_m=round(ds),
            )
        )
    return satirlar, mahalleler


def yuzde(x, n):
    return f"%{100 * x / n:.0f}" if n else "—"


def rapor(satirlar, mahalleler) -> str:
    n = len(mahalleler)
    farkli = [m for m in mahalleler if m["farkli"]]
    kus1_ulasilamaz = [m for m in mahalleler if m["kus1"]["yuru_kapi_m"] is None]
    fazla = [m["fazla_m"] for m in farkli if m["fazla_m"] is not None]
    ciftler = [s for s in satirlar if s["yuru_kapi_m"] is not None and s["kus_m"] > 0]
    oran = [s["yuru_kapi_m"] / s["kus_m"] for s in ciftler]
    oran_uzun = [s["yuru_kapi_m"] / s["kus_m"] for s in ciftler if s["kus_m"] >= KISA_KUS_M]
    oran_ag = [s["yuru_ag_m"] / s["kus_m"] for s in ciftler if s["kus_m"] >= KISA_KUS_M]
    disarda = [m for m in mahalleler if m["gercek_kus_sira"] > ADAY]
    ulasilamaz = [s for s in satirlar if s["yuru_kapi_m"] is None]
    karar = len(farkli) >= KARAR_MIN_MAHALLE and fazla and st.mean(fazla) >= KARAR_MIN_FAZLA_M

    L = [
        "# Kuş uçuşu vs yürüme mesafesi — toplanma alanları",
        "",
        "`data/scripts/rota_olcumu.py` ile üretildi. Başlangıç: 39 pilot mahallenin merkezi (OSM poligonunun ağırlık "
        f"merkezi). Her mahalle için kuş uçuşu en yakın {ADAY} toplanma alanı. Yürüme: OSM yaya ağı "
        "(`data/processed/yuruyus_agi.graphml`), backend'deki `yuruyus.py` ile aynı kural.",
        "",
        "**Karar kuralı (ölçümden önce yazıldı):** birinci alan en az "
        f"{KARAR_MIN_MAHALLE} mahallede değişirse ve bu mahallelerde kuş uçuşu birincisine yürümek ortalama en az "
        f"{KARAR_MIN_FAZLA_M} m fazla ise liste yürüme mesafesine göre sıralanır.",
        "",
        "## Özet",
        "",
        "| Ölçüt | Değer |",
        "|---|---|",
        f"| Kuş uçuşu birincisi ≠ yürüme birincisi | **{len(farkli)} / {n} mahalle** ({yuzde(len(farkli), n)}) |",
        f"| Bu mahallelerde kuş uçuşu birincisi kaç m fazla yürütüyor | ortalama {st.mean(fazla):.0f} m, "
        f"en çok {max(fazla):.0f} m |" if fazla else "| Fazla yürüme | — |",
        f"| Yürüme / kuş uçuşu (kapıdan kapıya, {len(ciftler)} çift) | ortalama **{st.mean(oran):.2f}×**, "
        f"medyan {st.median(oran):.2f}× |",
        f"| Aynı oran, kuş uçuşu ≥ {KISA_KUS_M} m olan {len(oran_uzun)} çift | ortalama {st.mean(oran_uzun):.2f}×, "
        f"medyan {st.median(oran_uzun):.2f}× |",
        f"| Yalnızca ağ üzerindeki yol / kuş uçuşu (≥ {KISA_KUS_M} m) | ortalama {st.mean(oran_ag):.2f}×, "
        f"medyan {st.median(oran_ag):.2f}× |",
        f"| Gerçek yürüme birincisi kuş uçuşu ilk {ADAY}'in dışında | {len(disarda)} mahalle |",
        f"| Rota bulunamayan çift | {len(ulasilamaz)} / {len(satirlar)} |",
        f"| Kuş uçuşu birincisine rota yok | {len(kus1_ulasilamaz)} mahalle |",
        "",
        f"**Karar: {'yürüme mesafesine göre sırala' if karar else 'kuş uçuşu sıralaması kalabilir'}.**",
        "",
    ]
    if farkli:
        L += [
            "## Birincisi değişen mahalleler",
            "",
            "| Mahalle | Kuş uçuşu birincisi (kuş / yürüme) | Yürüme birincisi (kuş / yürüme) | Fazla yürüme |",
            "|---|---|---|---|",
        ]
        for m in sorted(farkli, key=lambda m: -(m["fazla_m"] or 0)):
            k, y = m["kus1"], m["yuru1"]
            kk = f"{k['yuru_kapi_m']} m" if k["yuru_kapi_m"] is not None else "rota yok"
            L.append(
                f"| {m['mahalle']} ({m['ilce']}) | {k['alan']} ({k['kus_m']} / {kk}) | "
                f"{y['alan']} ({y['kus_m']} / {y['yuru_kapi_m']} m) | "
                f"{'—' if m['fazla_m'] is None else str(m['fazla_m']) + ' m'} |"
            )
        L.append("")
    L += [
        f"## En uç örnekler: yürüme / kuş uçuşu oranı en yüksek 8 çift (kuş uçuşu ≥ {KISA_KUS_M} m)",
        "",
        "| Mahalle | Alan | Kuş uçuşu | Yürüme | Oran |",
        "|---|---|---|---|---|",
    ]
    uc = sorted((s for s in ciftler if s["kus_m"] >= KISA_KUS_M), key=lambda s: -s["yuru_kapi_m"] / s["kus_m"])[:8]
    for s in uc:
        L.append(f"| {s['mahalle']} | {s['alan']} ({s['alan_mahalle']}) | {s['kus_m']} m | {s['yuru_kapi_m']} m | "
                 f"{s['yuru_kapi_m'] / s['kus_m']:.2f}× |")
    L += [
        "",
        "## En yakın alana yürüme mesafesi en uzun 5 mahalle",
        "",
        "| Mahalle | Yürüme birincisi | Yürüme | Kuş uçuşu |",
        "|---|---|---|---|",
    ]
    for m in sorted(mahalleler, key=lambda m: -m["gercek_x"])[:5]:
        L.append(f"| {m['mahalle']} ({m['ilce']}) | {m['gercek'].ad} | {m['gercek_x']} m | {m['gercek_kus_m']} m |")
    if disarda:
        L += ["", f"**Uyarı:** {len(disarda)} mahallede gerçek yürüme birincisi kuş uçuşu ilk {ADAY}'in dışında: "
              + ", ".join(f"{m['mahalle']} ({m['gercek'].ad}, kuş sırası {m['gercek_kus_sira']})" for m in disarda)]
    if ulasilamaz:
        L += ["", "## Rota bulunamayan çiftler", ""]
        L += [f"- {s['mahalle']} → {s['alan']} (hedefin ağa uzaklığı {s['hedef_baglanti_m']} m)" for s in ulasilamaz]
    L += [
        "",
        "## Notlar ve sınırlar",
        "",
        "- Başlangıç noktası mahalle merkezidir, kullanıcının evi değil. Sonuç \"mahalle içinde tipik bir nokta\" için "
        "geçerlidir; kullanıcı konumuyla sıralamada fark başka noktalarda daha büyük ya da küçük olabilir.",
        "- \"Kapıdan kapıya\" = başlangıçtan en yakın yaya düğümüne kuş uçuşu + ağ yolu + hedef düğümden alana kuş "
        "uçuşu. `/rota/yuru` bugün yalnızca ağ kısmını `yuruyusM` olarak döndürüyor.",
        "- OSM yaya ağı: kaldırımı ayrı çizilmemiş sokaklar yol ekseni üzerinden sayılır; merdiven, geçit ve kapalı "
        "site içi yollar OSM'de eksikse rota uzun çıkar. Deprem sonrası yıkıntı/kapalı yol hesaba katılmaz.",
        f"- Mahalle başına ortalama başlangıç bağlantısı: {st.mean(m['baslangic_baglanti_m'] for m in mahalleler):.0f} m.",
        "",
        "Veri: toplanma alanları `data/processed/toplanma_alanlari.csv`; yaya ağı © OpenStreetMap katkıcıları (ODbL).",
    ]
    return "\n".join(L) + "\n"


def main():
    satirlar, mahalleler = olc()
    alanlar = list(satirlar[0].keys())
    with open(CIKTI_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=alanlar, delimiter=";")
        w.writeheader()
        w.writerows(satirlar)
    CIKTI_MD.write_text(rapor(satirlar, mahalleler), encoding="utf-8")
    print(CIKTI_MD.read_text(encoding="utf-8").split("## Birincisi")[0])
    print("Yazıldı:", CIKTI_MD, CIKTI_CSV, sep="\n  ")


if __name__ == "__main__":
    main()
