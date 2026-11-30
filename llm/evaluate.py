"""
DepremHazır İstanbul — Hane profili çıkarma doğruluk testi

Test seti formatı (JSONL, her satır bir hane):
    {"id": "H001", "category": "Açık ve ayrıntılı", "text": "...", "expected": { ...tüm alanlar... }, "note": "opsiyonel"}

Kullanım:
    python evaluate.py data/test_set.jsonl
    python evaluate.py data/test_set.jsonl --models qwen2.5:3b llama3.2:3b qwen2.5:1.5b
    python evaluate.py data/test_set.jsonl --limit 5
    python evaluate.py data/test_set.jsonl --modes prompt hybrid      # iki yöntemi karşılaştır

Ana ölçütler (çoğu alan null olduğu için genel doğruluk tek başına yanıltıcı):
    Dolu alan doğruluğu : beklenen değeri OLAN alanlardan kaçını doğru çıkardı
    Uydurma oranı       : beklenen değeri null OLAN alanlardan kaçına değer yazdı (düşük = iyi)

Çıktılar (results/ klasörü):
    <model>_<zaman>.json        -> özet + her hane için detay
    <model>_<zaman>_errors.csv  -> sadece yanlış alanlar (ekip Excel'de inceleyebilir)
"""

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from extract import DEFAULT_MODE, FIELDS, MODES, VALIDATOR, extract_profile

RESULTS_DIR = Path(__file__).parent / "results"


def field_equal(field: str, pred, exp) -> bool:
    if pred is None or exp is None:
        return pred is None and exp is None
    if isinstance(pred, bool) or isinstance(exp, bool):   # Python'da True == 1, ayrı kontrol
        return pred is exp
    if field == "pets":
        return sorted(pred) == sorted(exp)
    return pred == exp


def load_test_set(path: Path) -> list[dict]:
    if not path.exists():
        sys.exit(f"Test seti bulunamadı: {path}")
    items = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        item = json.loads(line)
        errors = list(VALIDATOR.iter_errors(item["expected"]))
        if errors:
            sys.exit(f"Test seti satır {line_no} ({item.get('id')}): expected şemaya uymuyor -> {errors[0].message}")
        item.setdefault("category", "(yok)")
        items.append(item)
    return items


def pct(a: int, b: int) -> float:
    return round(a / b, 4) if b else 0.0


def evaluate_model(model: str, items: list[dict], mode: str = DEFAULT_MODE) -> dict:
    print(f"\n=== {model} [{mode}] ===")
    print("Isınma çağrısı (model yükleme süresi ölçüme katılmasın)...")
    extract_profile("Tek başıma yaşıyorum.", model=model, mode=mode)

    # sayaçlar: genel, alan bazında, kategori bazında
    filled_total = filled_correct = 0          # beklenen dolu
    null_total = hallucinations = 0            # beklenen null
    omissions = wrong_values = 0
    per_field = {f: {"filled": 0, "filled_ok": 0, "null": 0, "halluc": 0} for f in FIELDS}
    per_cat = defaultdict(lambda: {"n": 0, "filled": 0, "filled_ok": 0, "null": 0, "halluc": 0, "exact": 0})
    exact_matches = valid_count = 0
    latencies, details, error_rows = [], [], []

    for i, item in enumerate(items, 1):
        res = extract_profile(item["text"], model=model, mode=mode)
        latencies.append(res["latency_s"])
        pred = res["profile"] if res["valid"] else {}
        exp = item["expected"]
        cat = per_cat[item["category"]]
        cat["n"] += 1
        if res["valid"]:
            valid_count += 1

        field_results = {}
        for f in FIELDS:
            e, p = exp.get(f), pred.get(f)
            ok = res["valid"] and field_equal(f, p, e)
            field_results[f] = ok
            if e is None:
                null_total += 1; per_field[f]["null"] += 1; cat["null"] += 1
                if not ok:
                    hallucinations += 1; per_field[f]["halluc"] += 1; cat["halluc"] += 1
            else:
                filled_total += 1; per_field[f]["filled"] += 1; cat["filled"] += 1
                if ok:
                    filled_correct += 1; per_field[f]["filled_ok"] += 1; cat["filled_ok"] += 1
                elif p is None:
                    omissions += 1
                else:
                    wrong_values += 1
            if not ok and res["valid"]:
                kind = "hallucination" if e is None else ("omission" if p is None else "wrong_value")
                error_rows.append({
                    "id": item["id"], "category": item["category"], "field": f, "kind": kind,
                    "expected": json.dumps(e, ensure_ascii=False), "predicted": json.dumps(p, ensure_ascii=False),
                    "text": item["text"], "note": item.get("note", ""),
                })

        if not res["valid"]:
            error_rows.append({
                "id": item["id"], "category": item["category"], "field": "(tümü)", "kind": "invalid_output",
                "expected": "", "predicted": res["error"] or "", "text": item["text"], "note": item.get("note", ""),
            })
        elif all(field_results.values()):
            exact_matches += 1
            cat["exact"] += 1

        wrong = [f for f, ok in field_results.items() if not ok]
        status = "GEÇERSİZ" if not res["valid"] else ("TAM" if not wrong else f"{len(wrong)} hata: {', '.join(wrong)}")
        print(f"[{i:>2}/{len(items)}] {item['id']:<6} {res['latency_s']:>5.1f}s  {status}")

        details.append({
            "id": item["id"], "category": item["category"], "text": item["text"], "expected": exp,
            "predicted": res["profile"], "valid": res["valid"], "error": res["error"],
            "latency_s": res["latency_s"], "field_results": field_results, "warnings": res["warnings"],
            "llm_output": res.get("llm_output"),
            "clean_members": res.get("clean_members"), "corrections": res.get("corrections", []),
        })

    n = len(items)
    summary = {
        "model": model,
        "mode": mode,
        "n_items": n,
        "json_valid_rate": pct(valid_count, n),
        "filled_field_accuracy": pct(filled_correct, filled_total),
        "hallucination_rate": pct(hallucinations, null_total),
        "overall_field_accuracy": pct(filled_correct + null_total - hallucinations, filled_total + null_total),
        "all_null_baseline": pct(null_total, filled_total + null_total),
        "exact_match_rate": pct(exact_matches, n),
        "counts": {
            "filled_fields": filled_total, "filled_correct": filled_correct,
            "null_fields": null_total, "hallucinations": hallucinations,
            "omissions": omissions, "wrong_values": wrong_values,
        },
        "per_field": {
            f: {
                "filled_accuracy": pct(s["filled_ok"], s["filled"]) if s["filled"] else None,
                "filled_n": s["filled"],
                "hallucination_rate": pct(s["halluc"], s["null"]) if s["null"] else None,
            }
            for f, s in per_field.items()
        },
        "per_category": {
            c: {
                "n": s["n"],
                "filled_accuracy": pct(s["filled_ok"], s["filled"]),
                "hallucination_rate": pct(s["halluc"], s["null"]),
                "exact_match_rate": pct(s["exact"], s["n"]),
            }
            for c, s in per_cat.items()
        },
        "latency_avg_s": round(statistics.mean(latencies), 2),
        "latency_max_s": round(max(latencies), 2),
    }
    return {"summary": summary, "details": details, "error_rows": error_rows}


def save_results(model: str, mode: str, result: dict, test_path: Path) -> tuple[Path, Path]:
    RESULTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe = model.replace(":", "-").replace("/", "-") + f"_{mode}"
    json_path = RESULTS_DIR / f"{safe}_{stamp}.json"
    csv_path = RESULTS_DIR / f"{safe}_{stamp}_errors.csv"

    json_path.write_text(json.dumps(
        {"test_set": str(test_path), "summary": result["summary"], "details": result["details"]},
        ensure_ascii=False, indent=2,
    ), encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: Excel Türkçe karakterleri doğru açar
        writer = csv.DictWriter(
            f, fieldnames=["id", "category", "field", "kind", "expected", "predicted", "text", "note"]
        )
        writer.writeheader()
        writer.writerows(result["error_rows"])
    return json_path, csv_path


def fmt(x) -> str:
    return "   -" if x is None else f"%{x * 100:5.1f}"


def print_summary(s: dict):
    c = s["counts"]
    print(f"\n--- Özet: {s['model']} [{s['mode']}] ({s['n_items']} hane) ---")
    print(f"Geçerli JSON           : {fmt(s['json_valid_rate'])}")
    print(f"Dolu alan doğruluğu    : {fmt(s['filled_field_accuracy'])}  ({c['filled_correct']}/{c['filled_fields']})   <- ANA ÖLÇÜT")
    print(f"Uydurma oranı          : {fmt(s['hallucination_rate'])}  ({c['hallucinations']}/{c['null_fields']})   <- ANA ÖLÇÜT (düşük = iyi)")
    print(f"Genel alan doğruluğu   : {fmt(s['overall_field_accuracy'])}  (hepsine null yazan model: {fmt(s['all_null_baseline'])})")
    print(f"Tam doğru profil       : {fmt(s['exact_match_rate'])}")
    print(f"Kaçırma / yanlış değer : {c['omissions']} / {c['wrong_values']}")
    print(f"Süre ort / maks        : {s['latency_avg_s']}s / {s['latency_max_s']}s")

    print("\nAlan bazında            dolu doğr. (n)   uydurma")
    for f, v in sorted(s["per_field"].items(), key=lambda kv: (kv[1]["filled_accuracy"] is None, kv[1]["filled_accuracy"] or 0)):
        print(f"  {f:<28} {fmt(v['filled_accuracy'])} ({v['filled_n']:>2})   {fmt(v['hallucination_rate'])}")

    print("\nHane türüne göre         n   dolu doğr.  uydurma   tam doğru")
    for c_name, v in s["per_category"].items():
        print(f"  {c_name:<22} {v['n']:>2}   {fmt(v['filled_accuracy'])}    {fmt(v['hallucination_rate'])}   {fmt(v['exact_match_rate'])}")


def print_comparison(summaries: list[dict]):
    if len(summaries) < 2:
        return
    print("\n=== Model karşılaştırma ===")
    print(f"{'model [yöntem]':<24}{'json':>8}{'dolu doğr.':>12}{'uydurma':>10}{'tam':>8}{'ort s':>8}")
    for s in summaries:
        print(f"{s['model'] + ' [' + s['mode'] + ']':<24}{fmt(s['json_valid_rate']):>8}{fmt(s['filled_field_accuracy']):>12}"
              f"{fmt(s['hallucination_rate']):>10}{fmt(s['exact_match_rate']):>8}{s['latency_avg_s']:>8.2f}")


def main():
    parser = argparse.ArgumentParser(description="Hane profili çıkarma doğruluk testi.")
    parser.add_argument("test_set", type=Path)
    parser.add_argument("--models", nargs="+", default=["qwen2.5:3b"])
    parser.add_argument("--modes", nargs="+", default=[DEFAULT_MODE], choices=MODES,
                        help="prompt: sadece LLM, hybrid: LLM + kod (varsayılan).")
    parser.add_argument("--limit", type=int, default=None, help="Sadece ilk N haneyi test et.")
    args = parser.parse_args()

    items = load_test_set(args.test_set)
    if args.limit:
        items = items[: args.limit]
    print(f"{len(items)} hane yüklendi: {args.test_set}")

    summaries = []
    for model in args.models:
        for mode in args.modes:
            result = evaluate_model(model, items, mode)
            json_path, csv_path = save_results(model, mode, result, args.test_set)
            print_summary(result["summary"])
            print(f"\nKaydedildi: {json_path}\n            {csv_path}")
            summaries.append(result["summary"])

    print_comparison(summaries)


if __name__ == "__main__":
    main()
