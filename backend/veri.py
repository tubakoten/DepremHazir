"""
Veri yükleme: data/raw/ altındaki CSV'leri açılışta bir kez okuyup bellekte tutar.
(İlk sürüm. PostGIS'e geçince bu modülün yerini veritabanı sorguları alacak.)

Birleştirme kuralları — data/raw/VERI_KONTROL_RAPORU.md ile aynı:
- Mahalle listesi TÜİK 2025'ten gelir (961 kayıt, güncel idari adlar).
- İBB 2020 senaryo değerleri YALNIZCA tam UAVT kodu eşleşmesiyle bağlanır (950 kayıt).
- UAVT'si farklı olup sadece adla eşleşen 8 kayıt bağlanMAZ (rapor: "nüfus/hasar dağıtımı
  olarak kullanılmamalıdır"). Bu mahallelerde ve TÜİK'e yeni giren 3 mahallede risk ucu 404 döner.
- Hiçbir değer tahmin edilmez, ham değerler değiştirilmez.
"""

from __future__ import annotations

import csv
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from modeller import Coordinate, Gostergeler, IbbKaydi, Ilce, Kaynak, Mahalle, MahalleRisk, MahalleSiniri

VERI_KLASORU = Path(
    os.environ.get("DEPREMHAZIR_DATA_DIR", Path(__file__).resolve().parent.parent / "data")
)
IBB_CSV = VERI_KLASORU / "raw" / "deprem_senaryosu_ibb.csv"
TUIK_CSV = VERI_KLASORU / "raw" / "tuik_istanbul_mahalle_nufus_temiz.csv"
KONUM_JSON = VERI_KLASORU / "manual" / "yaklasik_konumlar.json"
# OSM mahalle sınırları (pilot ilçeler, UAVT eşleştirilmiş — data/raw/KAYNAKLAR.md §3)
SINIR_GEOJSON = VERI_KLASORU / "processed" / "mahalle_sinirlari_pilot.geojson"
# data/scripts/risk_score.py çıktısı. Yoksa riskPuani / riskSinifi null kalır.
RISK_CSV = VERI_KLASORU / "processed" / "mahalle_risk.csv"

PILOT_ILCELER = {"kadikoy", "maltepe"}

IBB_KAYNAK = Kaynak(ad="İBB Deprem Senaryosu Analiz Sonuçları", yil=2020)
TUIK_KAYNAK = Kaynak(ad="TÜİK ADNKS mahalle nüfusu", yil=2025)
YONTEM_KAYNAK = Kaynak(ad="DepremHazır göreli risk yöntemi v1 (belgeler/risk_yontemi.md)", yil=2026)

UYARI = (
    "Bu sayılar İBB'nin 2020 deprem senaryosu (Mw 7,5, gece) sonuçlarıdır; bir tahmin veya kesin hasar "
    "beklentisi değildir. Binanızın durumu için uzman incelemesi gerekir."
)
UYARI_DUSUK_NUFUS = (
    " Bu mahallede az kişi yaşadığı için oranlar küçük sayılara dayanıyor; risk sınıfını dikkatle yorumlayın."
)

# İBB CSV sütunu → API alanı
IBB_SUTUNLARI = {
    "cok_agir_hasarli_bina_sayisi": "cokAgirHasarliBina",
    "agir_hasarli_bina_sayisi": "agirHasarliBina",
    "orta_hasarli_bina_sayisi": "ortaHasarliBina",
    "hafif_hasarli_bina_sayisi": "hafifHasarliBina",
    "can_kaybi_sayisi": "canKaybi",
    "agir_yarali_sayisi": "agirYarali",
    "hastanede_tedavi_sayisi": "hastanedeTedavi",
    "hafif_yarali_sayisi": "hafifYarali",
    "dogalgaz_boru_hasari": "dogalgazBoruHasari",
    "icme_suyu_boru_hasari": "icmeSuyuBoruHasari",
    "atik_su_boru_hasari": "atikSuBoruHasari",
    "gecici_barinma": "geciciBarinma",
}

_TR = str.maketrans("çğıöşü", "cgiosu")


def tr_lower(s: str) -> str:
    """Türkçe küçük harf: İ→i, I→ı (Python'un .lower()'ı 'İ'yi 'i̇' yapar)."""
    return s.replace("İ", "i").replace("I", "ı").lower()


def slug(s: str) -> str:
    """mobile/src/data/mock/konum.ts içindeki slug() ile aynı sonucu verir."""
    s = tr_lower(s).translate(_TR)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def tr_sirala(s: str) -> list[int]:
    """Türk alfabesine göre sıralama anahtarı (Ç, Ğ, I/İ, Ö, Ş, Ü doğru yerde)."""
    alfabe = "0123456789 .-abcçdefgğhıijklmnoöprsştuüvyzqwx"
    return [alfabe.find(c) if c in alfabe else 100 + ord(c) for c in tr_lower(s)]


def _risk_puanlari() -> dict[str, dict[str, str]]:
    """UAVT → risk satırı. Dosya yoksa boş sözlük (puanlar null kalır)."""
    if not RISK_CSV.exists():
        return {}
    return {r["uavt"]: r for r in _csv(RISK_CSV)}


def _agirlik_merkezi(halka: list[list[float]]) -> Coordinate:
    """Poligon dış halkasının alan ağırlıklı merkezi (GeoJSON [boylam, enlem] sırası)."""
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(halka, halka[1:]):
        c = x1 * y2 - x2 * y1
        a += c
        cx += (x1 + x2) * c
        cy += (y1 + y2) * c
    return Coordinate(latitude=cy / (3 * a), longitude=cx / (3 * a))


def _sinirlar() -> dict[str, list[list[list[float]]]]:
    """UAVT → poligon halkaları. Dosya yoksa boş sözlük."""
    if not SINIR_GEOJSON.exists():
        return {}
    g = json.loads(SINIR_GEOJSON.read_text(encoding="utf-8"))
    sonuc = {}
    for f in g["features"]:
        if f["geometry"]["type"] != "Polygon":
            continue
        sonuc[str(f["properties"]["uavt"])] = f["geometry"]["coordinates"]
    return sonuc


def _csv(yol: Path) -> list[dict[str, str]]:
    with open(yol, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


@dataclass
class Veri:
    ilceler: list[Ilce]
    mahalleler: dict[str, Mahalle]  # mahalleId → Mahalle
    ilce_mahalleleri: dict[str, list[Mahalle]]  # ilceId → sıralı liste
    riskler: dict[str, MahalleRisk]  # mahalleId → MahalleRisk (yalnızca eşleşenler)
    eslesmeyen: list[str]  # risk verisi olmayan mahalleler (rapor için)
    puanli: int  # risk puanı olan mahalle sayısı (0 → risk_score.py çalıştırılmamış)
    sinirlar: dict[str, list[MahalleSiniri]]  # ilceId → poligonlar (yalnızca pilot ilçeler)


def yukle() -> Veri:
    tuik = _csv(TUIK_CSV)
    ibb = _csv(IBB_CSV)
    konum = json.loads(KONUM_JSON.read_text(encoding="utf-8"))
    puanlar = _risk_puanlari()
    sinir_geo = _sinirlar()

    ibb_uavt = {r["mahalle_koy_uavt"].strip(): r for r in ibb}
    if len(ibb_uavt) != len(ibb):
        raise ValueError("İBB dosyasında tekrarlanan UAVT kodu var")

    # --- İlçeler ---
    ilce_adlari = sorted({r["İlçe"].strip() for r in tuik}, key=tr_sirala)
    ilceler: list[Ilce] = []
    for ad in ilce_adlari:
        iid = slug(ad)
        m = konum["ilceler"].get(iid)
        if not m:
            raise ValueError(f"{ad} ({iid}) için yaklaşık merkez yok: {KONUM_JSON}")
        ilceler.append(
            Ilce(
                id=iid,
                ad=ad,
                pilot=iid in PILOT_ILCELER,
                merkez=Coordinate(latitude=m["latitude"], longitude=m["longitude"]),
            )
        )

    # --- Mahalleler + risk ---
    mahalleler: dict[str, Mahalle] = {}
    ilce_mahalleleri: dict[str, list[Mahalle]] = {i.id: [] for i in ilceler}
    riskler: dict[str, MahalleRisk] = {}
    eslesmeyen: list[str] = []

    for r in tuik:
        ilce_ad, mah_ad, uavt = r["İlçe"].strip(), r["Mahalle"].strip(), r["UAVT Kodu"].strip()
        iid = slug(ilce_ad)
        mid = f"{iid}-{slug(mah_ad)}"
        if mid in mahalleler:
            raise ValueError(f"Aynı ilçede aynı slug'a düşen iki mahalle: {mid}")

        halkalar = sinir_geo.get(uavt)
        mahalle = Mahalle(
            id=mid,
            ilceId=iid,
            ad=mah_ad,
            uavtKodu=uavt,
            merkez=_agirlik_merkezi(halkalar[0]) if halkalar else None,
        )
        mahalleler[mid] = mahalle
        ilce_mahalleleri[iid].append(mahalle)

        satir = ibb_uavt.get(uavt)
        if satir is None:
            eslesmeyen.append(f"{ilce_ad} / {mah_ad} ({uavt})")
            continue
        p = puanlar.get(uavt)
        riskler[mid] = MahalleRisk(
            mahalleId=mid,
            uavtKodu=uavt,
            riskPuani=float(p["risk_puani"]) if p else None,
            riskSinifi=int(p["risk_sinifi"]) if p else None,
            gostergeler=Gostergeler(**{alan: int(satir[sutun]) for sutun, alan in IBB_SUTUNLARI.items()}),
            nufus=int(r["Nüfus"]),
            kaynaklar=[IBB_KAYNAK, TUIK_KAYNAK, *([YONTEM_KAYNAK] if p else [])],
            ibbKaydi=IbbKaydi(ilce=satir["ilce_adi"], mahalle=satir["mahalle_adi"], uavtKodu=uavt),
            uyari=UYARI + (UYARI_DUSUK_NUFUS if p and p["dusuk_nufus"] == "True" else ""),
        )

    for liste in ilce_mahalleleri.values():
        liste.sort(key=lambda m: tr_sirala(m.ad))

    # Haritada boyanacak poligonlar (ilçe → liste)
    sinirlar: dict[str, list[MahalleSiniri]] = {i.id: [] for i in ilceler}
    for liste in ilce_mahalleleri.values():
        for m in liste:
            halkalar = sinir_geo.get(m.uavtKodu or "")
            if not halkalar:
                continue
            r = riskler.get(m.id)
            sinirlar[m.ilceId].append(
                MahalleSiniri(
                    mahalleId=m.id,
                    ad=m.ad,
                    riskSinifi=r.riskSinifi if r else None,
                    halkalar=[[Coordinate(latitude=y, longitude=x) for x, y in h] for h in halkalar],
                )
            )

    puanli = sum(1 for r in riskler.values() if r.riskPuani is not None)
    return Veri(ilceler, mahalleler, ilce_mahalleleri, riskler, eslesmeyen, puanli, sinirlar)
