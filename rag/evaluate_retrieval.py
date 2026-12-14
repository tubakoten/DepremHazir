"""
DepremHazır İstanbul — AFAD aramasının kalitesi (#15), Rabia'nın asistan test setiyle (#16).

    python rag/evaluate_retrieval.py --backends bm25
    python rag/evaluate_retrieval.py --backends bm25 ollama:nomic-embed-text ollama:nomic-embed-text-v2-moe ollama:bge-m3
    GEMINI_API_KEY=... python rag/evaluate_retrieval.py --backends gemini:gemini-embedding-001

Test seti: data/asistan_test.xlsx (no, soru, beklenen cevap, kaynak belge, sayfa, tür).
  25 "kaynakta var" sorusu -> arama ölçülür. 5 "kaynakta yok" sorusu -> en yüksek skor ayrıca raporlanır
  (asistanın "kaynaklarda yok" diyebilmesi için ileride eşik seçmekte kullanılır; 5 soru az, kesin eşik değil).

Ölçütler ("kaynakta var" soruları):
  belge@1, belge@4  doğru belge ilk 1 / ilk 4 sonuçta mı                    <- ANA ÖLÇÜT: belge@4
  sayfa@4           doğru belge + doğru sayfa ilk 4 sonuçta mı (kaynak gösterme için)
  MRR@10            doğru belgenin ilk 10'daki sırasının tersinin ortalaması

Seçim kuralı (ölçümden önce yazıldı, 14 Aralık):
  1. En yüksek belge@4.  2. Eşitse sayfa@4.
  3. Fark ≤ 1 soruysa (25'te 1) yerel / ücretsiz olan tercih edilir: bm25 > ollama > gemini;
     ollama modelleri arasında küçük olan (RAM, 8 GB Mac'te qwen2.5:3b ile birlikte çalışacak).
  Not: 25 soru küçük bir set; 1–2 soruluk farklar gürültü sayılır.

Çıktı: rag/results/<arka-uç>_<zaman>.json (soru bazında ilk 4) + ekranda tablo ve kaçırılan sorular.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from rag.search import get_index, search  # noqa: E402

ROOT = HERE.parent
TEST_PATH = ROOT / "data" / "asistan_test.xlsx"
RESULTS_DIR = HERE / "results"


def load_tests(path: Path) -> list[dict]:
    from openpyxl import load_workbook
    ws = load_workbook(path, read_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    header = [str(h).strip().lower() if h else "" for h in rows[0]]
    col = {name: header.index(name) for name in ("no", "soru", "kaynak belge", "sayfa", "tür")}
    tests = []
    for r in rows[1:]:
        if not r or r[col["soru"]] is None:
            continue
        tests.append({
            "no": r[col["no"]], "soru": str(r[col["soru"]]).strip(),
            "belge": (r[col["kaynak belge"]] or None), "sayfa": r[col["sayfa"]],
            "tur": str(r[col["tür"]]).strip(),
        })
    return tests


def evaluate(backend: str, tests: list[dict]) -> dict:
    t0 = time.perf_counter()
    index = get_index(backend)                       # embedding: ilk seferde parça vektörleri hesaplanır
    build_s = getattr(index, "build_seconds", None) or (time.perf_counter() - t0)

    per_q, latencies = [], []
    for t in tests:
        q0 = time.perf_counter()
        top10 = search(t["soru"], k=10, backend=backend, fallback=False)
        latencies.append(time.perf_counter() - q0)
        top4 = top10[:4]
        row = {**t, "top4": [{"id": p["id"], "dosya": p["dosya"], "sayfa": p["sayfa"], "skor": p["skor"]} for p in top4],
               "top1_skor": top10[0]["skor"] if top10 else None}
        if t["tur"] == "kaynakta var":
            docs10 = [p["dosya"] for p in top10]
            rank = docs10.index(t["belge"]) + 1 if t["belge"] in docs10 else None
            row.update({
                "belge@1": bool(top4) and top4[0]["dosya"] == t["belge"],
                "belge@4": any(p["dosya"] == t["belge"] for p in top4),
                "sayfa@4": any(p["dosya"] == t["belge"] and p["sayfa"] == t["sayfa"] for p in top4),
                "rr": 1 / rank if rank else 0.0,
            })
        per_q.append(row)

    var = [r for r in per_q if r["tur"] == "kaynakta var"]
    yok = [r for r in per_q if r["tur"] != "kaynakta var"]
    n = len(var)
    summary = {
        "backend": backend,
        "n_var": n, "n_yok": len(yok),
        "belge@1": sum(r["belge@1"] for r in var) / n,
        "belge@4": sum(r["belge@4"] for r in var) / n,
        "sayfa@4": sum(r["sayfa@4"] for r in var) / n,
        "mrr@10": sum(r["rr"] for r in var) / n,
        "belge@4_sayi": sum(r["belge@4"] for r in var),
        "sayfa@4_sayi": sum(r["sayfa@4"] for r in var),
        "top1_skor_var": [r["top1_skor"] for r in var],
        "top1_skor_yok": [r["top1_skor"] for r in yok],
        "indeks_sn": round(build_s, 2),
        "sorgu_ort_sn": round(statistics.mean(latencies), 3),
    }
    return {"summary": summary, "per_question": per_q}


def pct(x: float) -> str:
    return f"%{x * 100:5.1f}"


def print_summary(s: dict, per_q: list[dict]):
    print(f"\n--- {s['backend']} ({s['n_var']} 'kaynakta var' sorusu) ---")
    print(f"belge@1  : {pct(s['belge@1'])}")
    print(f"belge@4  : {pct(s['belge@4'])}  ({s['belge@4_sayi']}/{s['n_var']})   <- ANA ÖLÇÜT")
    print(f"sayfa@4  : {pct(s['sayfa@4'])}  ({s['sayfa@4_sayi']}/{s['n_var']})")
    print(f"MRR@10   : {s['mrr@10']:.3f}")
    v, y = s["top1_skor_var"], s["top1_skor_yok"]
    if v and y:
        print(f"en yüksek skor  'var': min {min(v):.3f} / medyan {statistics.median(v):.3f}"
              f"   'yok': medyan {statistics.median(y):.3f} / maks {max(y):.3f}")
        ayrilan = sum(x > max(y) for x in v)
        print(f"  'yok' sorularının en yükseğinden yüksek skor alan 'var' sorusu: {ayrilan}/{len(v)}")
    print(f"indeks {s['indeks_sn']} sn, sorgu ort. {s['sorgu_ort_sn']} sn")
    miss = [r for r in per_q if r["tur"] == "kaynakta var" and not r["sayfa@4"]]
    if miss:
        print("doğru sayfa ilk 4'te değil:")
        for r in miss:
            got = ", ".join(f"{p['dosya'].removeprefix('afad_').removesuffix('.pdf')} s.{p['sayfa']}" for p in r["top4"])
            mark = "belge de yok" if not r["belge@4"] else "belge var, sayfa yok"
            print(f"  {r['no']:>2}. {r['soru'][:48]:<48} beklenen {r['belge'].removeprefix('afad_').removesuffix('.pdf')} "
                  f"s.{r['sayfa']} [{mark}] → {got}")


def main():
    ap = argparse.ArgumentParser(description="AFAD arama kalitesi ölçümü")
    ap.add_argument("--backends", nargs="+", default=["bm25"])
    ap.add_argument("--test", type=Path, default=TEST_PATH)
    args = ap.parse_args()

    tests = load_tests(args.test)
    print(f"{len(tests)} soru yüklendi: {args.test.relative_to(ROOT) if args.test.is_relative_to(ROOT) else args.test}")
    RESULTS_DIR.mkdir(exist_ok=True)
    summaries = []
    for b in args.backends:
        try:
            res = evaluate(b, tests)
        except Exception as e:                       # bir arka uç çalışmazsa diğerleri ölçülsün
            print(f"\n--- {b}: ÇALIŞMADI → {e}")
            continue
        s = res["summary"]
        print_summary(s, res["per_question"])
        out = RESULTS_DIR / f"{b.replace(':', '-')}_{datetime.now():%Y%m%d_%H%M%S}.json"
        out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"kaydedildi: {out.relative_to(ROOT)}")
        summaries.append(s)

    if len(summaries) > 1:
        print("\n=== Karşılaştırma ===")
        print(f"{'arka uç':<34}{'belge@1':>9}{'belge@4':>9}{'sayfa@4':>9}{'MRR':>7}{'sorgu sn':>10}")
        for s in summaries:
            print(f"{s['backend']:<34}{pct(s['belge@1']):>9}{pct(s['belge@4']):>9}{pct(s['sayfa@4']):>9}"
                  f"{s['mrr@10']:>7.3f}{s['sorgu_ort_sn']:>10}")


if __name__ == "__main__":
    main()
