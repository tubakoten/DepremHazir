"""Issue #24 kabul kriteri: 5 mahalle için risk açıklaması örnekleri.

Çalışan backend'den (issue-24-risk-explain dalı) açıklamaları alır, otomatik
kontrolleri yapar ve belgeler/risk_aciklama_ornekleri.md dosyasını yazar.
Kullanım (repo kökünde, backend açıkken):
    python llm/risk_aciklama_ornekleri.py
    python llm/risk_aciklama_ornekleri.py --api http://localhost:8000
"""
import argparse
import csv
import re
import time
from datetime import datetime
from pathlib import Path

import requests

KOK = Path(__file__).resolve().parent.parent
RISK_CSV = KOK / "data" / "processed" / "mahalle_risk.csv"
CIKTI = KOK / "belgeler" / "risk_aciklama_ornekleri.md"
UYARI = "deprem tahmini değildir"
ETIKET = {1: "Çok düşük", 2: "Düşük", 3: "Orta", 4: "Yüksek", 5: "Çok yüksek"}

# Her risk sınıfından bir mahalle (1 en düşük, 5 en yüksek), iki pilot ilçeden.
ORNEKLER = [
    ("maltepe-buyukbakkalkoy", "Maltepe", "Büyükbakkalköy"),
    ("kadikoy-kozyatagi", "Kadıköy", "Kozyatağı"),
    ("kadikoy-acibadem", "Kadıköy", "Acıbadem"),
    ("kadikoy-zuhtupasa", "Kadıköy", "Zühtüpaşa"),
    ("maltepe-yali", "Maltepe", "Yalı"),
]


def ilce_ortalamalari():
    toplam = {}
    with RISK_CSV.open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f, delimiter=";"):
            if r["risk_puani"]:
                toplam.setdefault(r["ilce"], []).append(float(r["risk_puani"]))
    return {ilce: sum(p) / len(p) for ilce, p in toplam.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="http://localhost:8000")
    args = ap.parse_args()
    ort = ilce_ortalamalari()
    satirlar, sorun = [], 0
    for mid, ilce, ad in ORNEKLER:
        # Süre, risk kartının beklediği süredir: bu dalda /risk açıklamayı da üretiyor.
        # İlk ölçüm için backend'i yeni başlatın (açıklamalar bellekte önbelleğe alınıyor).
        bas = time.perf_counter()
        risk = requests.get(f"{args.api}/mahalleler/{mid}/risk", timeout=90).json()
        sure = time.perf_counter() - bas
        aciklama = risk.get("aciklama")
        if aciklama is None:
            aciklama = requests.get(f"{args.api}/mahalleler/{mid}/risk/aciklama", timeout=90).json()["aciklama"]
        govde = (aciklama or "").replace("İBB 2020", "")  # uyarıdaki yıl sayılmaz
        kontroller = {
            "açıklama geldi": bool(aciklama),
            "uyarıdaki yıl dışında rakam yok": bool(aciklama) and not re.search(r"\d", govde),
            "uyarı cümlesi var": bool(aciklama) and UYARI in aciklama,
        }
        sorun += sum(not v for v in kontroller.values())
        print(f"{ilce} / {ad}: sınıf {risk.get('riskSinifi')}, {sure:.1f} sn, "
              + ", ".join(f"{k}: {'✓' if v else '✗'}" for k, v in kontroller.items()))
        satirlar.append(
            f"### {ad} ({ilce}) — göreli risk {ETIKET.get(risk.get('riskSinifi'), '?')} "
            f"({risk.get('riskSinifi')}/5), puan {risk.get('riskPuani')}\n\n"
            f"İlçe ortalaması (kodun hesapladığı): {ort.get(ilce, float('nan')):.1f} · "
            f"Risk kartının bekleme süresi: {sure:.1f} sn\n\n"
            f"> {aciklama or '(açıklama yok)'}\n\n"
            + "\n".join(f"- [{'x' if v else ' '}] {k}" for k, v in kontroller.items())
            + "\n- [ ] Elle kontrol: kartta olmayan bir bilgi yok, korkutucu ya da "
              "\"binanız güvenli\" gibi bir ifade yok\n"
        )
    model = "GEMINI_MODEL (.env)"
    CIKTI.write_text(
        "# Risk açıklaması örnekleri (issue #24)\n\n"
        f"Oluşturma: {datetime.now():%d.%m.%Y %H:%M} · Model: {model} · "
        "Her risk sınıfından bir mahalle (1 en düşük, 5 en yüksek).\n"
        "Otomatik kontroller scriptin; son madde elle işaretlenir.\n\n"
        + "\n".join(satirlar),
        encoding="utf-8",
    )
    print(f"\n{CIKTI.relative_to(KOK)} yazıldı. Otomatik kontrolde sorun: {sorun}")


if __name__ == "__main__":
    main()
