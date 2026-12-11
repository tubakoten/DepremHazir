"""
Mahalle göreli deprem risk puanı (issue #6). Yöntem: belgeler/risk_yontemi.md

Çalıştırma (repo kökünden, önce merge_ibb_tuik.py):
    python data/scripts/risk_score.py
    python data/scripts/risk_score.py --ornek "Kadıköy" "Acıbadem"     # bir mahallenin hesabını adım adım yazdır

Girdi : data/processed/mahalle_birlesik.csv
Çıktı : data/processed/mahalle_risk.csv
        data/processed/risk_duyarlilik.md   (farklı ağırlık / normalizasyon seçenekleriyle karşılaştırma)

ÖNEMLİ: Puan GÖRELİDİR. "Bu mahalle İstanbul'daki diğer mahallelere göre İBB 2020 gece senaryosunda
ne kadar ağır etkileniyor?" sorusunu cevaplar. Deprem tahmini değildir; bina bazında bilgi vermez.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[2]
GIRDI = KOK / "data" / "processed" / "mahalle_birlesik.csv"
CIKTI = KOK / "data" / "processed" / "mahalle_risk.csv"
DUYARLILIK = KOK / "data" / "processed" / "risk_duyarlilik.md"

YONTEM_SURUMU = "v1"

# ---------------------------------------------------------------------------
# Ayarlar — değiştirirseniz belgeler/risk_yontemi.md'yi de güncelleyin
# ---------------------------------------------------------------------------

# Göstergeler ve ağırlıklar (toplam 1). Eşit ağırlık: gerekçe yöntem belgesinde, Soru 4.
AGIRLIKLAR = {
    "can_guvenligi": 1 / 3,  # (can kaybı + ağır yaralı) / nüfus × 1000
    "barinma": 1 / 3,  # geçici barınma ihtiyacı olan hane / nüfus × 1000
    "yapi_hasari": 1 / 3,  # (çok ağır + ağır hasarlı bina) / hasarlı bina toplamı
}

# Sınıf sayısı ve yöntemi: eşit sayılı dilimler (quantile). 5 → beşte bir dilimler.
SINIF_SAYISI = 5
ETIKETLER = {1: "Çok düşük", 2: "Düşük", 3: "Orta", 4: "Yüksek", 5: "Çok yüksek"}

# Bu nüfusun altındaki mahallelerde oranlar küçük sayılara dayanır → uyarı bayrağı
DUSUK_NUFUS_ESIGI = 1000


# ---------------------------------------------------------------------------


def gostergeler(df: pd.DataFrame) -> pd.DataFrame:
    """Ham İBB sayılarından üç göstergeyi hesaplar (oranlar; mahalle büyüklüğünden bağımsız)."""
    hasarli = df[
        ["cok_agir_hasarli_bina_sayisi", "agir_hasarli_bina_sayisi", "orta_hasarli_bina_sayisi", "hafif_hasarli_bina_sayisi"]
    ].sum(axis=1)
    agir = df["cok_agir_hasarli_bina_sayisi"] + df["agir_hasarli_bina_sayisi"]
    return pd.DataFrame(
        {
            "can_guvenligi": (df["can_kaybi_sayisi"] + df["agir_yarali_sayisi"]) / df["nufus"] * 1000,
            "barinma": df["gecici_barinma"] / df["nufus"] * 1000,
            "yapi_hasari": (agir / hasarli.replace(0, np.nan)).fillna(0.0),
        },
        index=df.index,
    ).astype(float)


def normalize(g: pd.DataFrame, yontem: str = "yuzdelik") -> pd.DataFrame:
    """
    yuzdelik: yüzdelik sıra (0–1]. Uç değerlere dayanıklı (OECD/JRC el kitabındaki "ranking").
    minmax  : (x - min) / (max - min). Duyarlılık analizi için.
    """
    if yontem == "yuzdelik":
        return g.rank(pct=True, method="average")
    if yontem == "minmax":
        return (g - g.min()) / (g.max() - g.min())
    raise ValueError(yontem)


def puanla(g: pd.DataFrame, agirliklar: dict[str, float], yontem: str = "yuzdelik") -> pd.Series:
    n = normalize(g, yontem)
    toplam = sum(agirliklar.values())
    return 100 * sum(n[k] * w for k, w in agirliklar.items()) / toplam


def siniflandir(puan: pd.Series) -> pd.Series:
    """Eşit sayılı dilimler: her sınıfta mahallelerin ~1/5'i."""
    return pd.qcut(puan.rank(method="first"), SINIF_SAYISI, labels=range(1, SINIF_SAYISI + 1)).astype(int)


def ornek_yazdir(df: pd.DataFrame, g: pd.DataFrame, ilce: str, mahalle: str) -> None:
    sec = df[(df.ilce == ilce) & (df.mahalle == mahalle)]
    if sec.empty:
        print(f"Bulunamadı: {ilce} / {mahalle}")
        return
    i = sec.index[0]
    r = df.loc[i]
    p = normalize(g)
    print(f"\n=== Örnek hesap: {ilce} / {mahalle} (UAVT {r.uavt}) ===")
    print(f"Nüfus (TÜİK 2025): {r.nufus}")
    i_ = lambda c: int(r[c])  # noqa: E731
    print(
        f"İBB: çok ağır {i_('cok_agir_hasarli_bina_sayisi')}, ağır {i_('agir_hasarli_bina_sayisi')}, "
        f"orta {i_('orta_hasarli_bina_sayisi')}, hafif {i_('hafif_hasarli_bina_sayisi')} bina; "
        f"can kaybı {i_('can_kaybi_sayisi')}, ağır yaralı {i_('agir_yarali_sayisi')}, "
        f"geçici barınma {i_('gecici_barinma')} hane"
    )
    for k in AGIRLIKLAR:
        print(f"  {k:14} = {g.at[i, k]:.4f}   → yüzdelik sıra {p.at[i, k]:.4f}  (ağırlık {AGIRLIKLAR[k]:.3f})")
    print(f"Puan = 100 × Σ(ağırlık × yüzdelik) = {df.at[i, 'risk_puani']:.2f}")
    print(f"Sınıf = {df.at[i, 'risk_sinifi']} ({df.at[i, 'risk_etiketi']})")


def duyarlilik(df: pd.DataFrame, g: pd.DataFrame, ana_sinif: pd.Series) -> str:
    """Seçeneklerin sonucu ne kadar değiştirdiğini raporlar (OECD/JRC: belirsizlik ve duyarlılık analizi)."""
    senaryolar = {
        "Can güvenliği ağırlıklı (0,50 / 0,25 / 0,25)": ({"can_guvenligi": 0.5, "barinma": 0.25, "yapi_hasari": 0.25}, "yuzdelik"),
        "Barınma ağırlıklı (0,25 / 0,50 / 0,25)": ({"can_guvenligi": 0.25, "barinma": 0.5, "yapi_hasari": 0.25}, "yuzdelik"),
        "Yapı hasarı ağırlıklı (0,25 / 0,25 / 0,50)": ({"can_guvenligi": 0.25, "barinma": 0.25, "yapi_hasari": 0.5}, "yuzdelik"),
        "Eşit ağırlık, min-max normalizasyon": (AGIRLIKLAR, "minmax"),
        "Yapı hasarı olmadan (0,5 / 0,5 / 0)": ({"can_guvenligi": 0.5, "barinma": 0.5, "yapi_hasari": 0.0}, "yuzdelik"),
    }
    pilot = df.ilce.isin(["Kadıköy", "Maltepe"])
    satirlar = [
        f"# Risk puanı duyarlılık analizi ({YONTEM_SURUMU})",
        "",
        "`python data/scripts/risk_score.py` ile üretildi. Ana yöntem: eşit ağırlık + yüzdelik sıra + beşte bir dilim.",
        "Her satır, ana yöntemle karşılaştırıldığında mahallelerin sınıfının ne kadar değiştiğini gösterir.",
        "",
        "| Seçenek | Aynı sınıf | En çok 1 sınıf fark | Pilot ilçelerde aynı sınıf |",
        "|---|---|---|---|",
    ]
    for ad, (w, yontem) in senaryolar.items():
        s = siniflandir(puanla(g, w, yontem))
        fark = (s - ana_sinif).abs()
        satirlar.append(
            f"| {ad} | %{(fark == 0).mean() * 100:.0f} | %{(fark <= 1).mean() * 100:.0f} | "
            f"%{(fark[pilot] == 0).mean() * 100:.0f} |"
        )
    korelasyon = g.corr(method="spearman").round(2)
    satirlar += [
        "",
        "## Göstergeler arası Spearman korelasyonu",
        "",
        "| | can_guvenligi | barinma | yapi_hasari |",
        "|---|---|---|---|",
        *[f"| {k} | " + " | ".join(f"{v:.2f}" for v in korelasyon.loc[k]) + " |" for k in korelasyon.index],
        "",
    ]
    return "\n".join(satirlar)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ornek", nargs=2, metavar=("ILCE", "MAHALLE"), help="Bir mahallenin hesabını adım adım yazdır")
    args = ap.parse_args()

    tum = pd.read_csv(GIRDI, sep=";", encoding="utf-8-sig", dtype={"uavt": str, "uavt_ibb": str})
    # Rapor kuralı: yalnızca tam UAVT eşleşmesi kullanılır
    df = tum[tum.eslesme == "uavt"].copy().reset_index(drop=True)

    g = gostergeler(df)
    df["risk_puani"] = puanla(g, AGIRLIKLAR).round(2)
    df["risk_sinifi"] = siniflandir(df["risk_puani"])
    df["risk_etiketi"] = df["risk_sinifi"].map(ETIKETLER)
    df["dusuk_nufus"] = df["nufus"] < DUSUK_NUFUS_ESIGI
    for k in AGIRLIKLAR:
        df[f"g_{k}"] = g[k].round(4)
    df["yontem"] = YONTEM_SURUMU

    cikti = df[
        ["ilce", "mahalle", "uavt", "nufus", "risk_puani", "risk_sinifi", "risk_etiketi", "dusuk_nufus",
         *[f"g_{k}" for k in AGIRLIKLAR], "yontem"]
    ].sort_values(["ilce", "mahalle"])
    cikti.to_csv(CIKTI, sep=";", index=False, encoding="utf-8-sig")
    DUYARLILIK.write_text(duyarlilik(df, g, df["risk_sinifi"]), encoding="utf-8")

    print(f"Yazıldı: {CIKTI} ({len(cikti)} mahalle) ve {DUYARLILIK.name}")
    print("\nSınıflara göre mahalle sayısı:")
    for s, n in df["risk_sinifi"].value_counts().sort_index().items():
        aralik = df.loc[df.risk_sinifi == s, "risk_puani"]
        print(f"  {s} {ETIKETLER[s]:11} {n:4} mahalle   puan {aralik.min():5.1f} – {aralik.max():5.1f}")
    print(f"Nüfusu {DUSUK_NUFUS_ESIGI}'in altında (uyarılı): {int(df.dusuk_nufus.sum())} mahalle")

    print("\nPilot ilçeler:")
    for ilce in ["Kadıköy", "Maltepe"]:
        p = df[df.ilce == ilce].sort_values("risk_puani", ascending=False)
        dag = p.risk_sinifi.value_counts().sort_index().to_dict()
        print(f"  {ilce}: sınıf dağılımı {dag}")
        for r in p.itertuples():
            print(f"    {r.mahalle:20} {r.risk_puani:5.1f}  {r.risk_sinifi} {r.risk_etiketi}")

    if args.ornek:
        ornek_yazdir(df, g, *args.ornek)
    return 0


if __name__ == "__main__":
    sys.exit(main())
