"""
İBB 2020 deprem senaryosu + TÜİK 2025 mahalle nüfusu birleştirme (issue #1).

Çalıştırma (repo kökünden):
    python data/scripts/merge_ibb_tuik.py

Kurallar data/raw/VERI_KONTROL_RAPORU.md ile aynıdır:
- Mahalle listesi ve adları TÜİK 2025'ten (güncel idari adlar).
- eslesme = "uavt": UAVT kodu birebir aynı (beklenen 950).
- eslesme = "ad":   UAVT farklı, ilçe + mahalle adı (normalize) tekil olarak aynı (beklenen 8).
                    Rapor: "nüfus/hasar dağıtımı olarak kullanılmamalıdır" → İBB değerleri yine
                    yazılır ama risk scripti bu satırları KULLANMAZ.
- eslesme = "yok":  İBB'de karşılığı yok (beklenen 3). İBB sütunları boş kalır.
- İBB'de olup TÜİK'te olmayan kayıtlar (beklenen 1: Ümraniye Saray) yalnızca rapora yazılır.
- Hiçbir değer tahmin edilmez; ham değerler değiştirilmez.

Çıktılar:
    data/processed/mahalle_birlesik.csv   (UTF-8 BOM, ';' ayraçlı — Türkçe Excel'de doğru açılır)
    data/processed/eslesme_raporu.md
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

KOK = Path(__file__).resolve().parents[2]
IBB_CSV = KOK / "data" / "raw" / "deprem_senaryosu_ibb.csv"
TUIK_CSV = KOK / "data" / "raw" / "tuik_istanbul_mahalle_nufus_temiz.csv"
CIKTI = KOK / "data" / "processed"

IBB_SAYISAL = [
    "cok_agir_hasarli_bina_sayisi",
    "agir_hasarli_bina_sayisi",
    "orta_hasarli_bina_sayisi",
    "hafif_hasarli_bina_sayisi",
    "can_kaybi_sayisi",
    "agir_yarali_sayisi",
    "hastanede_tedavi_sayisi",
    "hafif_yarali_sayisi",
    "dogalgaz_boru_hasari",
    "icme_suyu_boru_hasari",
    "atik_su_boru_hasari",
    "gecici_barinma",
]

_TR = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def normalize(s: str) -> str:
    """Büyük/küçük harf, Türkçe harfler, boşluk ve noktalama farkını yok sayar (rapordaki yöntem)."""
    s = s.replace("İ", "i").replace("I", "ı").lower().translate(_TR)
    return re.sub(r"[^a-z0-9]", "", s)


def main() -> int:
    ibb = pd.read_csv(IBB_CSV, sep=";", encoding="utf-8-sig", dtype={"mahalle_koy_uavt": str})
    tuik = pd.read_csv(TUIK_CSV, sep=";", encoding="utf-8-sig", dtype={"UAVT Kodu": str})
    tuik = tuik.rename(columns={"İlçe": "ilce", "Mahalle": "mahalle", "UAVT Kodu": "uavt", "Nüfus": "nufus"})
    ibb = ibb.rename(columns={"mahalle_koy_uavt": "uavt_ibb", "ilce_adi": "ibb_ilce_adi", "mahalle_adi": "ibb_mahalle_adi"})

    # 1) Tam UAVT eşleşmesi
    birlesik = tuik[["ilce", "mahalle", "uavt", "nufus"]].merge(ibb, left_on="uavt", right_on="uavt_ibb", how="left")
    birlesik["eslesme"] = birlesik["uavt_ibb"].notna().map({True: "uavt", False: "yok"})

    # 2) UAVT'si eşleşmeyenler için tekil ilçe + mahalle adı eşleşmesi
    kullanilan = set(birlesik.loc[birlesik.eslesme == "uavt", "uavt_ibb"])
    ibb_kalan = ibb[~ibb.uavt_ibb.isin(kullanilan)].copy()
    ibb_kalan["anahtar"] = ibb_kalan.ibb_ilce_adi.map(normalize) + "|" + ibb_kalan.ibb_mahalle_adi.map(normalize)
    tekil_ibb = ibb_kalan.drop_duplicates("anahtar", keep=False).set_index("anahtar")

    tuik_anahtar = birlesik.ilce.map(normalize) + "|" + birlesik.mahalle.map(normalize)
    tekil_tuik = set(tuik_anahtar[tuik_anahtar.duplicated(keep=False) == False])  # noqa: E712
    for i in birlesik.index[birlesik.eslesme == "yok"]:
        a = tuik_anahtar[i]
        if a in tekil_ibb.index and a in tekil_tuik:
            satir = tekil_ibb.loc[a]
            for c in ["uavt_ibb", "ibb_ilce_adi", "ibb_mahalle_adi", *IBB_SAYISAL]:
                birlesik.at[i, c] = satir[c]
            birlesik.at[i, "eslesme"] = "ad"

    # 3) İBB'de olup TÜİK'e bağlanamayanlar
    bagli = set(birlesik.uavt_ibb.dropna())
    sadece_ibb = ibb[~ibb.uavt_ibb.isin(bagli)]

    for c in IBB_SAYISAL:
        birlesik[c] = birlesik[c].astype("Int64")
    sutunlar = ["ilce", "mahalle", "uavt", "nufus", "eslesme", "uavt_ibb", "ibb_ilce_adi", "ibb_mahalle_adi", *IBB_SAYISAL]
    birlesik = birlesik[sutunlar].sort_values(["ilce", "mahalle"]).reset_index(drop=True)

    CIKTI.mkdir(parents=True, exist_ok=True)
    birlesik.to_csv(CIKTI / "mahalle_birlesik.csv", sep=";", index=False, encoding="utf-8-sig")

    sayim = birlesik.eslesme.value_counts().to_dict()
    pilot = birlesik[birlesik.ilce.isin(["Kadıköy", "Maltepe"])]
    satirlar = [
        "# İBB–TÜİK eşleşme raporu",
        "",
        "`python data/scripts/merge_ibb_tuik.py` ile üretildi. Kurallar: `data/raw/VERI_KONTROL_RAPORU.md`.",
        "",
        "| Durum | Kayıt |",
        "|---|---|",
        f"| TÜİK 2025 mahalle | {len(tuik)} |",
        f"| İBB 2020 mahalle | {len(ibb)} |",
        f"| Tam UAVT eşleşmesi (`uavt`) | {sayim.get('uavt', 0)} |",
        f"| Sadece ad eşleşmesi (`ad`) — riskte kullanılmaz | {sayim.get('ad', 0)} |",
        f"| TÜİK'te var, İBB'de yok (`yok`) | {sayim.get('yok', 0)} |",
        f"| İBB'de var, TÜİK'te yok | {len(sadece_ibb)} |",
        "",
        "## Ad eşleşmesi (UAVT farklı)",
        "",
        "| İlçe | Mahalle | TÜİK UAVT | İBB UAVT |",
        "|---|---|---|---|",
        *[f"| {r.ilce} | {r.mahalle} | {r.uavt} | {r.uavt_ibb} |" for r in birlesik[birlesik.eslesme == "ad"].itertuples()],
        "",
        "## İBB'de karşılığı olmayan TÜİK mahalleleri",
        "",
        *[f"- {r.ilce} / {r.mahalle} ({r.uavt})" for r in birlesik[birlesik.eslesme == "yok"].itertuples()],
        "",
        "## TÜİK'te karşılığı olmayan İBB kayıtları",
        "",
        *[f"- {r.ibb_ilce_adi} / {r.ibb_mahalle_adi} ({r.uavt_ibb})" for r in sadece_ibb.itertuples()],
        "",
        "## Pilot ilçeler",
        "",
        *[
            f"- {ilce}: {len(g)} mahalle, {int((g.eslesme == 'uavt').sum())} tanesi UAVT ile eşleşti"
            for ilce, g in pilot.groupby("ilce")
        ],
        "",
    ]
    (CIKTI / "eslesme_raporu.md").write_text("\n".join(satirlar), encoding="utf-8")

    print(f"Yazıldı: {CIKTI / 'mahalle_birlesik.csv'} ({len(birlesik)} satır)")
    print(f"Eşleşme: {sayim} · sadece İBB'de: {len(sadece_ibb)}")
    beklenen = {"uavt": 950, "ad": 8, "yok": 3}
    if sayim != beklenen or len(sadece_ibb) != 1:
        print(f"UYARI: Sayılar VERI_KONTROL_RAPORU ile aynı değil (beklenen {beklenen}, sadece İBB 1).")
        return 1
    print("Sayılar VERI_KONTROL_RAPORU ile aynı.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
