"""
Toplanma alanlarına koordinat ve m² ekleme (issue #5).

Çalıştırma (repo kökünden; internet gerekir, ilk çalıştırmada OSM'den indirir):
    pip install -r data/scripts/requirements.txt
    python data/scripts/geocode_toplanma.py
    python data/scripts/geocode_toplanma.py --yenile      # OSM verisini yeniden indir

Girdi
    data/raw/toplanma_alanlari.xlsx                      (Maltepe, Kadıköy, "Maltepe önceki" sayfaları)
    data/processed/mahalle_sinirlari_pilot.geojson       (Rabia, #4 — mahalle poligonları, UAVT'li)
    data/raw/tuik_istanbul_mahalle_nufus_temiz.csv       (mahalle adları + UAVT)
    data/manual/toplanma_elle.csv                        (elle bulunan koordinatlar — B adımı)

Çıktı
    data/raw/osm_toplanma_<ilce>.json                    (OSM ham cevabı, tarihli; ODbL)
    data/processed/toplanma_alanlari.csv                 (352 kayıt, tümü)
    data/processed/toplanma_eslesmeyen.csv               (koordinatı bulunamayanlar + en iyi OSM adayı)
    data/processed/toplanma_raporu.md

İlkeler (AGENTS.md / issue #5):
    - Koordinat tahmin edilmez. Emin olunmayan eşleşme kabul edilmez, "eşleşmeyen" listesine aday olarak yazılır.
    - Ham Excel değiştirilmez. Tekrar eden kayıtlar silinmez, `tekrar_mi` ile işaretlenir.
    - Her kaydın koordinatının nereden geldiği `konum_kaynagi` sütununda: belediye / osm / elle / (boş).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

import openpyxl
import requests
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, shape
from shapely.ops import polygonize, unary_union

KOK = Path(__file__).resolve().parents[2]
EXCEL = KOK / "data" / "raw" / "toplanma_alanlari.xlsx"
SINIRLAR = KOK / "data" / "processed" / "mahalle_sinirlari_pilot.geojson"
TUIK = KOK / "data" / "raw" / "tuik_istanbul_mahalle_nufus_temiz.csv"
ELLE = KOK / "data" / "manual" / "toplanma_elle.csv"
CIKTI = KOK / "data" / "processed"

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# ---------------------------------------------------------------------------
# Ayarlar
# ---------------------------------------------------------------------------
ESIK_KABUL = 0.85  # ad benzerliği bunun altındaysa otomatik kabul yok
FARK_BELIRSIZ = 0.05  # en iyi iki aday bu kadar yakınsa "belirsiz" → kabul yok
TAMPON_M = 250  # mahalle poligonunun bu kadar dışına taşan adaylar da değerlendirilir (sınırdaki parklar)
TEKRAR_MESAFE_M = 40  # aynı ilçede bu mesafeden yakın iki alan → olası tekrar
TEKRAR_AD_BENZERLIK = 0.90

# Excel'deki mahalle yazımı → TÜİK 2025 yazımı (yalnızca normalize edince tutmayanlar)
MAHALLE_DUZELT = {
    ("Maltepe", "Küçükyalı"): "Küçükyalı Merkez",
    ("Kadıköy", "CADDEPOSTAN"): "Caddebostan",
    ("Kadıköy", "SAHRAYICEDİD"): "Sahrayıcedit",
}

SAYFALAR = {"Maltepe": "MAL", "Kadıköy": "KAD"}

# Alan türü ↔ OSM etiketleri (tür uyuşmazsa eşleşme denenmez)
TUR_ANAHTAR = [
    ("okul", ("okul", "lise", "kolej", "anaokul", "egitim", "ihl", "universite", "halkegitim")),
    ("cami", ("cami", "mescit")),
    ("pazar", ("pazar",)),
    ("spor", ("spor", "saha", "stad", "tesis", "gosteri")),
    ("park", ("park", "bahce", "koru", "yesil", "mesire", "piknik", "meydan", "alan")),
]
OSM_TUR = {
    "okul": {("amenity", v) for v in ("school", "kindergarten", "college", "university", "community_centre")},
    "cami": {("amenity", "place_of_worship")},
    "pazar": {("amenity", "marketplace")},
    "spor": {("leisure", v) for v in ("pitch", "sports_centre", "stadium", "track")},
    "park": {("leisure", v) for v in ("park", "garden", "playground", "recreation_ground", "common")}
    | {("landuse", v) for v in ("grass", "recreation_ground", "village_green")}
    | {("place", "square")},
}

# Ad karşılaştırmasında atılan genel kelimeler (boşluksuz ada da uygulanır)
GENEL = [
    "parki", "park", "bahcesi", "bahce", "sokagi", "sokak", "sok", "caddesi", "cadde", "cad", "mahallesi", "mah",
    "ilkogretimokulu", "ilkogretim", "avlusu", "avlu",
    "ilkokulu", "ortaokulu", "anadolulisesi", "lisesi", "imamhatip", "anaokulu", "okulu", "camii", "cami",
    "sporsalonu", "spor", "tesisi", "tesisleri", "alani", "alan", "ibb", "bha", "acil", "toplanma",
]


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------
_TR = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def norm(s: str | None) -> str:
    """Büyük/küçük harf, Türkçe harf, boşluk ve noktalama farkını yok sayar. 'İ.H.L.' → 'ihl'."""
    s = (s or "").replace("İ", "i").replace("I", "ı").lower().translate(_TR)
    return re.sub(r"[^a-z0-9]", "", s)


def cekirdek(ad: str | None) -> str:
    """Genel kelimeler atılmış ad (en uzun önce). Boş kalırsa tam ad."""
    n = norm(ad)
    c = n
    for g in sorted(GENEL, key=len, reverse=True):
        c = c.replace(g, "")
    return c or n


def tur(ad: str | None) -> str | None:
    n = norm(ad)
    for t, anahtarlar in TUR_ANAHTAR:
        if any(a in n for a in anahtarlar):
            return t
    return None


_KADEME = [  # (aranan parça, kademe) — "ihl" = imam hatip lisesi
    ("anaokul", "anaokul"), ("ilkokul", "ilkokul"), ("ortaokul", "ortaokul"), ("ihl", "imamhatip"),
    ("imamhatip", "imamhatip"), ("lise", "lise"), ("ihl", "lise"), ("universite", "universite"),
    ("ilkogretim", "ilkogretim"),
]
# "İlköğretim Okulu" 2012 öncesi addır; OSM'de çok okul hâlâ böyle kayıtlı. Aynı okul bugün ilkokul ve/veya ortaokuldur.
_ILKOGRETIM_KARSILIGI = {"ilkokul", "ortaokul"}


def kademe(ad: str | None) -> frozenset[str]:
    """Okul kademesi: 'Orhangazi İlkokulu' → {ilkokul}, 'ORHANGAZİANADOLUİ.H.L.' → {imamhatip, lise}."""
    n = norm(ad)
    return frozenset(k for parca, k in _KADEME if parca in n)


def uyumlu(ad_a: str, ad_b: str, tur_b: set[str] | None = None) -> bool:
    """
    İki ad aynı yeri gösterebilir mi? Genel kelimeler atıldığı için 'Atatürk Parkı' ile 'Atatürk İlkokulu'
    ya da 'Orhangazi İlkokulu' ile 'Orhangazi Lisesi' aynı çekirdeğe düşer; bunları tür ve kademe ayırır.
    """
    ta = tur(ad_a)
    tb = tur_b if tur_b is not None else ({tur(ad_b)} - {None})
    if ta and tb and ta not in tb:
        return False
    ka, kb = kademe(ad_a), kademe(ad_b)
    if ka and kb and ka != kb:
        for x, y in ((ka, kb), (kb, ka)):
            if x == {"ilkogretim"} and y <= _ILKOGRETIM_KARSILIGI:
                return True
        return False
    return True


def _onek_at(c: str, onekler: list[str]) -> str:
    """'goztepeihsankursunoglu' → 'ihsankursunoglu' (mahalle/ilçe adı önekse ve geriye ≥4 harf kalıyorsa)."""
    for o in onekler:
        if o and c.startswith(o) and len(c) - len(o) >= 4:
            return c[len(o):]
    return c


def benzerlik(a: str, b: str, onekler: list[str] | None = None) -> float:
    """
    Ad benzerliği (0–1). `onekler`: kaydın mahalle ve ilçe adı; OSM'de okullar çoğu zaman
    "Göztepe İhsan Kurşunoğlu Anadolu Lisesi" gibi yer adıyla başlar, Excel'de başlamaz (ya da tersi).
    """
    ca, cb = cekirdek(a), cekirdek(b)
    puan = max(SequenceMatcher(None, ca, cb).ratio(), SequenceMatcher(None, norm(a), norm(b)).ratio() * 0.95)
    if onekler:
        oa, ob = _onek_at(ca, onekler), _onek_at(cb, onekler)
        if (oa, ob) != (ca, cb):
            puan = max(puan, SequenceMatcher(None, oa, ob).ratio())
    return puan


def metre_olcek(lat: float) -> tuple[float, float]:
    """Derece → metre (yerel eşdikdörtgen yaklaşımı; mahalle ölçeğinde hata < %0,5)."""
    return 111_320 * math.cos(math.radians(lat)), 110_540


def alan_m2(g) -> float:
    if g.is_empty or g.geom_type not in ("Polygon", "MultiPolygon"):
        return 0.0
    kx, ky = metre_olcek(g.centroid.y)
    return g.area * kx * ky


def mesafe_m(a: Point, b: Point) -> float:
    kx, ky = metre_olcek((a.y + b.y) / 2)
    return math.hypot((a.x - b.x) * kx, (a.y - b.y) * ky)


def tampon(g, metre: float):
    kx, _ = metre_olcek(g.centroid.y)
    return g.buffer(metre / kx)


# ---------------------------------------------------------------------------
# Veri yükleme
# ---------------------------------------------------------------------------
@dataclass
class Kayit:
    kayit_id: str
    ilce: str
    mahalle_kaynak: str
    alan_adi: str
    adres: str | None
    enlem: float | None
    boylam: float | None
    alan_m2: float | None
    kaynak_linki: str | None
    kaynak_notu: str | None
    mahalle: str = ""
    mahalle_uavt: str = ""
    konum_kaynagi: str = ""
    alan_m2_kaynagi: str = ""
    osm_id: str = ""
    osm_ad: str = ""
    eslesme_puani: float | None = None
    en_iyi_aday: str = ""
    neden: str = ""
    mahalle_kontrol: str = ""
    tekrar_mi: bool = False
    tekrar_grubu: str = ""
    duzeltme: list[str] = field(default_factory=list)


def excel_oku() -> tuple[list[Kayit], dict[tuple[str, float], float]]:
    wb = openpyxl.load_workbook(EXCEL, data_only=True)
    kayitlar: list[Kayit] = []
    for sayfa, kisa in SAYFALAR.items():
        ws = wb[sayfa]
        bas = [c.value for c in ws[1]]
        for satir_no, r in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            d = dict(zip(bas, r))
            if not d.get("Alan adı") or not d.get("Mahalle"):
                continue  # boş satır
            kayitlar.append(
                Kayit(
                    kayit_id=f"{kisa}-{satir_no:03d}",
                    ilce=d["İlçe"],
                    mahalle_kaynak=d["Mahalle"],
                    alan_adi=str(d["Alan adı"]).strip(),
                    adres=d.get("Adres"),
                    enlem=d.get("Enlem"),
                    boylam=d.get("Boylam"),
                    alan_m2=d.get("Alan (m²)"),
                    kaynak_linki=d.get("Kaynak linki"),
                    kaynak_notu=d.get("Konum notu") or d.get("Kaynak tarihi"),
                )
            )
    # "Maltepe önceki" (2019): (norm ad, boylam) → enlem — hatalı enlemlerin doğrusu burada
    onceki = {}
    ws = wb["Maltepe önceki"]
    bas = [c.value for c in ws[1]]
    for r in ws.iter_rows(min_row=2, values_only=True):
        d = dict(zip(bas, r))
        if d.get("Enlem") and d.get("Boylam"):
            onceki[(norm(d["Alan adı"]), round(float(d["Boylam"]), 6))] = float(d["Enlem"])
    return kayitlar, onceki


def mahalleleri_yukle():
    tuik = {}
    with open(TUIK, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            tuik[(r["İlçe"], norm(r["Mahalle"]))] = (r["Mahalle"], r["UAVT Kodu"])
    g = json.loads(SINIRLAR.read_text(encoding="utf-8"))
    poligon = {str(f["properties"]["uavt"]): shape(f["geometry"]) for f in g["features"]}
    return tuik, poligon


# ---------------------------------------------------------------------------
# OSM
# ---------------------------------------------------------------------------
def overpass_sorgusu(bbox: tuple[float, float, float, float]) -> str:
    g, b, k, d = bbox  # güney, batı, kuzey, doğu
    kutu = f"({g},{b},{k},{d})"
    secici = [
        'nwr["name"]["leisure"~"^(park|garden|playground|recreation_ground|common|pitch|sports_centre|stadium|track)$"]',
        'nwr["name"]["amenity"~"^(school|kindergarten|college|university|community_centre|place_of_worship|marketplace)$"]',
        'way["name"]["landuse"~"^(grass|recreation_ground|village_green)$"]',
        'nwr["name"]["place"="square"]',
    ]
    return "[out:json][timeout:180];(" + "".join(s + kutu + ";" for s in secici) + ");out tags geom;"


def osm_indir(ilce: str, bbox, yenile: bool) -> dict:
    yol = KOK / "data" / "raw" / f"osm_toplanma_{norm(ilce)}.json"
    if yol.exists() and not yenile:
        return json.loads(yol.read_text(encoding="utf-8"))
    print(f"  OSM'den indiriliyor: {ilce} (Overpass API, 1–2 dk sürebilir)…")
    for deneme in range(3):
        try:
            r = requests.post(OVERPASS_URL, data={"data": overpass_sorgusu(bbox)}, timeout=240,
                              headers={"User-Agent": "DepremHazir-bitirme-projesi/0.1 (Dogus Universitesi)"})
            r.raise_for_status()
            veri = r.json()
            veri["_indirme_tarihi"] = date.today().isoformat()
            yol.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
            return veri
        except requests.RequestException as e:
            print(f"  Overpass hatası ({e}); {10 * (deneme + 1)} sn sonra tekrar…")
            time.sleep(10 * (deneme + 1))
    sys.exit(f"OSM verisi indirilemedi: {ilce}. İnternet bağlantısını kontrol edip tekrar deneyin.")


@dataclass
class OsmAlan:
    osm_id: str
    ad: str
    etiketler: set[tuple[str, str]]
    geom: object  # shapely

    @property
    def tur(self) -> set[str]:
        return {t for t, etk in OSM_TUR.items() if self.etiketler & etk}


def _geometri(e: dict):
    if e["type"] == "node":
        return Point(e["lon"], e["lat"])
    if e["type"] == "way":
        pts = [(p["lon"], p["lat"]) for p in e.get("geometry", [])]
        if len(pts) >= 4 and pts[0] == pts[-1]:
            return Polygon(pts)
        return LineString(pts) if len(pts) >= 2 else None
    if e["type"] == "relation":
        dis, ic = [], []
        for m in e.get("members", []):
            pts = [(p["lon"], p["lat"]) for p in m.get("geometry", []) or []]
            if len(pts) >= 2:
                (ic if m.get("role") == "inner" else dis).append(LineString(pts))
        if not dis:
            return None
        g = unary_union(list(polygonize(dis)))
        if ic:
            g = g.difference(unary_union(list(polygonize(ic))))
        return g if not g.is_empty else None
    return None


def osm_alanlari(veri: dict) -> list[OsmAlan]:
    sonuc = []
    for e in veri.get("elements", []):
        t = e.get("tags", {})
        g = _geometri(e)
        if not t.get("name") or g is None or g.is_empty:
            continue
        if not g.is_valid:
            g = g.buffer(0)
        sonuc.append(OsmAlan(f"{e['type']}/{e['id']}", t["name"], set(t.items()), g))
    return sonuc


# ---------------------------------------------------------------------------
# Eşleştirme
# ---------------------------------------------------------------------------
def mahalle_bul(k: Kayit, tuik):
    ad = MAHALLE_DUZELT.get((k.ilce, k.mahalle_kaynak), k.mahalle_kaynak)
    hit = tuik.get((k.ilce, norm(ad)))
    if hit:
        k.mahalle, k.mahalle_uavt = hit
        if ad != k.mahalle_kaynak:
            k.duzeltme.append(f"mahalle adı '{k.mahalle_kaynak}' → '{k.mahalle}'")


def hatali_enlem_duzelt(k: Kayit, onceki):
    if k.enlem or not k.boylam or "hatalı enlem" not in (k.kaynak_notu or ""):
        return
    dogru = onceki.get((norm(k.alan_adi), round(float(k.boylam), 6)))
    if dogru is None:  # adı biraz farklı olabilir ("Güvercinlik" / "Güvercinlik Sokak"): boylam birebir aynı olanı ara
        adaylar = [v for (_, by), v in onceki.items() if by == round(float(k.boylam), 6)]
        dogru = adaylar[0] if len(adaylar) == 1 else None
    if dogru is not None:
        hatali = re.search(r"hatalı enlem: (\d+)", k.kaynak_notu).group(1)
        k.enlem = dogru
        k.duzeltme.append(f"hatalı enlem {hatali} → {dogru} ('Maltepe önceki' sayfasından, boylam aynı)")


def eslestir(k: Kayit, osm: list[OsmAlan], poligon) -> None:
    mpol = poligon.get(k.mahalle_uavt)
    if mpol is None:
        k.neden = "mahalle poligonu yok"
        return
    kapsam = tampon(mpol, TAMPON_M)
    onekler = [norm(k.mahalle), norm(k.ilce), "istanbul"]
    adaylar = []
    for o in osm:
        if not kapsam.contains(o.geom.representative_point()):
            continue  # mahalleye sadece değen alan değil, noktası mahallede (+250 m) olan alan (ör. çok kampüslü üniversite)
        if not uyumlu(k.alan_adi, o.ad, o.tur or None):
            continue  # tür ya da okul kademesi uyuşmuyor (park ↔ okul, ilkokul ↔ lise)
        adaylar.append((benzerlik(k.alan_adi, o.ad, onekler), o))
    adaylar.sort(key=lambda x: -x[0])
    if not adaylar:
        k.neden = "mahallede adı olan OSM alanı yok"
        return
    p1, o1 = adaylar[0]
    k.en_iyi_aday = f"{o1.ad} ({o1.osm_id}, {p1:.2f})"
    # Aynı isimli tek bir yeri temsil eden parçalar (aynı ad, birbirine değen) belirsizlik sayılmaz
    rakip = [(p, o) for p, o in adaylar[1:] if p >= p1 - FARK_BELIRSIZ and norm(o.ad) != norm(o1.ad)]
    if p1 < ESIK_KABUL:
        k.neden = f"ad benzerliği düşük ({p1:.2f})"
        return
    if rakip:
        k.neden = f"belirsiz: '{o1.ad}' ve '{rakip[0][1].ad}' ({rakip[0][0]:.2f})"
        return
    # Aynı adlı parçaları birleştir (ör. bir parkın iki poligonu)
    parcalar = unary_union([o.geom for p, o in adaylar if norm(o.ad) == norm(o1.ad) and p >= ESIK_KABUL])
    nokta = parcalar.representative_point() if parcalar.geom_type != "Point" else parcalar
    k.osm_id, k.osm_ad, k.eslesme_puani = o1.osm_id, o1.ad, round(p1, 3)
    if not k.enlem:
        k.enlem, k.boylam, k.konum_kaynagi = round(nokta.y, 6), round(nokta.x, 6), "osm"
    m2 = alan_m2(parcalar)
    # Cami poligonu OSM'de çoğu zaman binanın kendisidir, toplanılacak avlu değil → m² alınmaz (null kalır)
    if "cami" in o1.tur:
        m2 = 0
    if not k.alan_m2 and m2 > 0:
        k.alan_m2, k.alan_m2_kaynagi = round(m2), "osm"


def mahalle_kontrol(k: Kayit, poligon, uavt_ad: dict[str, str]):
    if not (k.enlem and k.boylam):
        return
    p = Point(float(k.boylam), float(k.enlem))
    if poligon.get(k.mahalle_uavt) and poligon[k.mahalle_uavt].contains(p):
        k.mahalle_kontrol = "mahallede"
        return
    for u, pol in poligon.items():
        if pol.contains(p):
            k.mahalle_kontrol = f"komşu mahallede ({uavt_ad.get(u, u)})"
            return
    k.mahalle_kontrol = "pilot mahallelerin dışında"


def elle_uygula(kayitlar: list[Kayit]) -> int:
    if not ELLE.exists():
        ELLE.parent.mkdir(parents=True, exist_ok=True)
        ELLE.write_text("kayit_id;enlem;boylam;not\n", encoding="utf-8-sig")
        return 0
    idx = {k.kayit_id: k for k in kayitlar}
    n = 0
    with open(ELLE, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            k = idx.get((r.get("kayit_id") or "").strip())
            if not k:
                continue
            if r.get("enlem") and r.get("boylam"):
                k.enlem = float(str(r["enlem"]).replace(",", "."))
                k.boylam = float(str(r["boylam"]).replace(",", "."))
                k.konum_kaynagi = "elle"
                k.neden = ""
                n += 1
            if r.get("not"):
                k.duzeltme.append(f"elle not: {r['not']}")
    return n


def tekrarlari_isaretle(kayitlar: list[Kayit]) -> int:
    """Union-find: aynı ilçede (aynı mahalle + çok benzer ad) ya da aynı OSM nesnesi ya da < 40 m."""
    ebeveyn = list(range(len(kayitlar)))

    def bul(i):
        while ebeveyn[i] != i:
            ebeveyn[i] = ebeveyn[ebeveyn[i]]
            i = ebeveyn[i]
        return i

    for i, a in enumerate(kayitlar):
        for j in range(i + 1, len(kayitlar)):
            b = kayitlar[j]
            if a.ilce != b.ilce:
                continue
            ayni = (
                a.mahalle == b.mahalle
                and uyumlu(a.alan_adi, b.alan_adi)
                and benzerlik(a.alan_adi, b.alan_adi) >= TEKRAR_AD_BENZERLIK
            ) or (a.osm_id and a.osm_id == b.osm_id)
            if not ayni and a.enlem and b.enlem:
                ayni = mesafe_m(Point(float(a.boylam), float(a.enlem)), Point(float(b.boylam), float(b.enlem))) < TEKRAR_MESAFE_M
            if ayni:
                ebeveyn[bul(j)] = bul(i)
    gruplar: dict[int, list[int]] = {}
    for i in range(len(kayitlar)):
        gruplar.setdefault(bul(i), []).append(i)
    for kok, uyeler in gruplar.items():
        if len(uyeler) > 1:
            for n, i in enumerate(uyeler):
                kayitlar[i].tekrar_grubu = kayitlar[uyeler[0]].kayit_id
                kayitlar[i].tekrar_mi = n > 0  # ilk kayıt "asıl", diğerleri tekrar
    return len(gruplar)


# ---------------------------------------------------------------------------
# Çıktı
# ---------------------------------------------------------------------------
SUTUNLAR = [
    "kayit_id", "ilce", "mahalle", "mahalle_uavt", "alan_adi", "adres", "enlem", "boylam", "konum_kaynagi",
    "alan_m2", "alan_m2_kaynagi", "osm_id", "osm_ad", "eslesme_puani", "mahalle_kontrol", "tekrar_mi",
    "tekrar_grubu", "mahalle_kaynak", "kaynak_linki", "kaynak_notu", "duzeltme",
]


def yaz(kayitlar: list[Kayit], benzersiz: int, osm_tarih: dict[str, str]) -> None:
    CIKTI.mkdir(parents=True, exist_ok=True)

    def satir(k: Kayit):
        d = {s: getattr(k, s) for s in SUTUNLAR if s != "duzeltme"}
        d["duzeltme"] = " | ".join(k.duzeltme)
        d["tekrar_mi"] = "evet" if k.tekrar_mi else "hayır"
        return d

    with open(CIKTI / "toplanma_alanlari.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, SUTUNLAR, delimiter=";")
        w.writeheader()
        w.writerows(satir(k) for k in kayitlar)

    eslesmeyen = [k for k in kayitlar if not (k.enlem and k.boylam)]
    with open(CIKTI / "toplanma_eslesmeyen.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["kayit_id", "ilce", "mahalle", "alan_adi", "adres", "neden", "en_iyi_osm_aday", "tekrar_mi"])
        for k in eslesmeyen:
            w.writerow([k.kayit_id, k.ilce, k.mahalle, k.alan_adi, k.adres, k.neden, k.en_iyi_aday,
                        "evet" if k.tekrar_mi else "hayır"])

    satirlar = ["# Toplanma alanları — koordinat raporu", "",
                f"`python data/scripts/geocode_toplanma.py` ile üretildi ({date.today().isoformat()}).",
                f"OSM verisi indirme tarihi: {', '.join(f'{i} {t}' for i, t in osm_tarih.items())}. "
                "© OpenStreetMap katkıcıları, ODbL.", "",
                "| İlçe | Kayıt | Belediye | OSM | Elle | Koordinatsız | m² var | Mahalle dışında | Tekrar (işaretli) |",
                "|---|---|---|---|---|---|---|---|---|"]
    for ilce in SAYFALAR:
        L = [k for k in kayitlar if k.ilce == ilce]
        c = lambda f: sum(1 for k in L if f(k))  # noqa: E731
        satirlar.append(
            f"| {ilce} | {len(L)} | {c(lambda k: k.konum_kaynagi == 'belediye')} | {c(lambda k: k.konum_kaynagi == 'osm')} | "
            f"{c(lambda k: k.konum_kaynagi == 'elle')} | {c(lambda k: not k.enlem)} | {c(lambda k: k.alan_m2)} | "
            f"{c(lambda k: k.mahalle_kontrol and k.mahalle_kontrol != 'mahallede')} | {c(lambda k: k.tekrar_mi)} |"
        )
    satirlar += ["", f"**Benzersiz alan (tekrarlar tek sayılınca): {benzersiz}** / {len(kayitlar)} kayıt", "",
                 "## Kendi mahallesinin dışına düşen koordinatlar (kontrol edilmeli)", ""]
    satirlar += [f"- {k.kayit_id} {k.alan_adi} ({k.mahalle}) — {k.konum_kaynagi}: {k.mahalle_kontrol}"
                 for k in kayitlar if k.mahalle_kontrol and k.mahalle_kontrol != "mahallede"] or ["- yok"]
    satirlar += ["", "## Yapılan düzeltmeler", ""]
    satirlar += [f"- {k.kayit_id} {k.alan_adi}: {'; '.join(k.duzeltme)}" for k in kayitlar if k.duzeltme] or ["- yok"]
    satirlar += ["", "## Koordinatsız kalma nedenleri", ""]
    nedenler: dict[str, int] = {}
    for k in kayitlar:
        if not k.enlem:
            anahtar = re.sub(r"\(.*", "", k.neden).split(":")[0].strip() or "bilinmiyor"
            nedenler[anahtar] = nedenler.get(anahtar, 0) + 1
    satirlar += [f"- {n}: {s}" for n, s in sorted(nedenler.items(), key=lambda x: -x[1])] or ["- yok"]
    satirlar += ["", "Elle doldurmak için: `data/manual/toplanma_elle.csv` (kayit_id;enlem;boylam;not). "
                 "Script her çalıştığında bu dosyayı uygular.", ""]
    (CIKTI / "toplanma_raporu.md").write_text("\n".join(satirlar), encoding="utf-8")


# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yenile", action="store_true", help="OSM verisini yeniden indir")
    args = ap.parse_args()

    kayitlar, onceki = excel_oku()
    tuik, poligon = mahalleleri_yukle()
    uavt_ad = {u: ad for (_, _), (ad, u) in tuik.items()}
    print(f"{len(kayitlar)} kayıt okundu ({', '.join(f'{i} {sum(k.ilce == i for k in kayitlar)}' for i in SAYFALAR)})")

    for k in kayitlar:
        mahalle_bul(k, tuik)
        hatali_enlem_duzelt(k, onceki)
        if k.enlem and k.boylam:
            k.konum_kaynagi = "belediye"
        if k.alan_m2:
            k.alan_m2_kaynagi = "belediye"
    eslesmeyen_mahalle = sorted({(k.ilce, k.mahalle_kaynak) for k in kayitlar if not k.mahalle_uavt})
    if eslesmeyen_mahalle:
        print(f"UYARI: TÜİK'te bulunamayan mahalle adları: {eslesmeyen_mahalle} → MAHALLE_DUZELT'e ekleyin")

    osm_tarih = {}
    for ilce in SAYFALAR:
        uavtler = {k.mahalle_uavt for k in kayitlar if k.ilce == ilce and k.mahalle_uavt}
        ilce_pol = unary_union([poligon[u] for u in uavtler if u in poligon])
        b, g, d, k_ = tampon(ilce_pol, TAMPON_M).bounds
        veri = osm_indir(ilce, (round(g, 5), round(b, 5), round(k_, 5), round(d, 5)), args.yenile)
        osm_tarih[ilce] = veri.get("_indirme_tarihi", "?")
        osm = osm_alanlari(veri)
        print(f"{ilce}: OSM'de adı olan {len(osm)} park/okul/cami/spor/pazar alanı")
        for k in kayitlar:
            if k.ilce == ilce:
                eslestir(k, osm, poligon)

    n_elle = elle_uygula(kayitlar)
    for k in kayitlar:
        mahalle_kontrol(k, poligon, uavt_ad)
    benzersiz = tekrarlari_isaretle(kayitlar)
    yaz(kayitlar, benzersiz, osm_tarih)

    print("\n=== Sonuç ===")
    for ilce in SAYFALAR:
        L = [k for k in kayitlar if k.ilce == ilce]
        aranan = [k for k in L if k.konum_kaynagi != "belediye"]
        osm_n = sum(k.konum_kaynagi == "osm" for k in L)
        print(f"{ilce:8} {len(L):3} kayıt | belediye {sum(k.konum_kaynagi == 'belediye' for k in L):3} | "
              f"OSM {osm_n:3} (aranan {len(aranan)} kaydın %{100 * osm_n / max(1, len(aranan)):.0f}'i) | "
              f"elle {sum(k.konum_kaynagi == 'elle' for k in L):3} | koordinatsız {sum(not k.enlem for k in L):3} | "
              f"m² {sum(1 for k in L if k.alan_m2):3}")
    print(f"Elle dosyasından uygulanan: {n_elle}")
    print(f"Benzersiz alan: {benzersiz} / {len(kayitlar)} kayıt (tekrar işaretli: {sum(k.tekrar_mi for k in kayitlar)})")
    print(f"Kendi mahallesinin dışına düşen: {sum(1 for k in kayitlar if k.mahalle_kontrol and k.mahalle_kontrol != 'mahallede')}")
    print(f"\nYazıldı: {CIKTI / 'toplanma_alanlari.csv'}\n         {CIKTI / 'toplanma_eslesmeyen.csv'}\n"
          f"         {CIKTI / 'toplanma_raporu.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
