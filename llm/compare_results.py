"""
İki evaluate.py sonucunu karşılaştırır (öncesi / sonrası).

Kullanım:
    python compare_results.py results/ONCEKI.json results/SONRAKI.json

Çıktı:
    - ana ölçütler yan yana (dolu alan doğruluğu, uydurma, tam doğru profil, süre)
    - değişen alanlar (dolu doğruluk / uydurma)
    - hane bazında düzelen (+) ve bozulan (-) alanlar
"""

import json
import sys
from pathlib import Path


def load(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        sys.exit(f"Dosya bulunamadı: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def pct(v) -> str:
    return "   -  " if v is None else f"%{v * 100:5.1f}"


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    before, after = load(sys.argv[1]), load(sys.argv[2])
    b, a = before["summary"], after["summary"]

    print(f"ÖNCE : {Path(sys.argv[1]).name}  [{b.get('model')} {b.get('mode', '')}]")
    print(f"SONRA: {Path(sys.argv[2]).name}  [{a.get('model')} {a.get('mode', '')}]\n")

    rows = [
        ("Dolu alan doğruluğu", "filled_field_accuracy"),
        ("Uydurma oranı", "hallucination_rate"),
        ("Tam doğru profil", "exact_match_rate"),
        ("Genel alan doğruluğu", "overall_field_accuracy"),
    ]
    print(f"{'':24}{'önce':>9}{'sonra':>9}{'fark':>9}")
    for label, key in rows:
        d = (a[key] - b[key]) * 100
        print(f"{label:24}{pct(b[key]):>9}{pct(a[key]):>9}{d:>+8.1f}")
    print(f"{'Süre ort. (sn)':24}{b['latency_avg_s']:>9}{a['latency_avg_s']:>9}{a['latency_avg_s'] - b['latency_avg_s']:>+8.2f}")

    print("\nDeğişen alanlar (dolu doğr. / uydurma):")
    changed = False
    for f in a["per_field"]:
        x, y = b["per_field"].get(f, {}), a["per_field"][f]
        if (x.get("filled_accuracy"), x.get("hallucination_rate")) != (y["filled_accuracy"], y["hallucination_rate"]):
            changed = True
            print(f"  {f:<30} {pct(x.get('filled_accuracy'))} / {pct(x.get('hallucination_rate'))}"
                  f"  ->  {pct(y['filled_accuracy'])} / {pct(y['hallucination_rate'])}")
    if not changed:
        print("  (yok)")

    old = {d["id"]: d for d in before["details"]}
    print("\nHane bazında (+ düzelen, - bozulan):")
    n_fixed = n_broke = 0
    for d in after["details"]:
        o = old.get(d["id"])
        if not o:
            continue
        fixed = [f for f, ok in d["field_results"].items() if ok and not o["field_results"].get(f, False)]
        broke = [f for f, ok in d["field_results"].items() if not ok and o["field_results"].get(f, False)]
        n_fixed += len(fixed)
        n_broke += len(broke)
        if fixed or broke:
            line = f"  {d['id']}:"
            if fixed:
                line += f" +{', '.join(fixed)}"
            if broke:
                line += f"  -{', '.join(broke)}"
            print(line)
    print(f"\nToplam: {n_fixed} alan düzeldi, {n_broke} alan bozuldu.")


if __name__ == "__main__":
    main()
