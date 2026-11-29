"""
DepremHazır İstanbul — Hane profili çıkarma doğruluk testi

Test seti formatı (JSONL, her satır bir hane):
    {"id": "h01", "text": "hane açıklaması...", "expected": { ...15 alanın hepsi... }}

Kullanım:
    python evaluate.py data/test_set.jsonl
    python evaluate.py data/test_set.jsonl --models qwen2.5:3b llama3.2:3b qwen2.5:1.5b
    python evaluate.py data/test_set.jsonl --limit 5

Çıktılar (results/ klasörü):
    <model>_<zaman>.json        -> özet + her hane için detay
    <model>_<zaman>_errors.csv  -> sadece yanlış alanlar (ekip Excel'de inceleyebilir)
"""

import argparse
import csv
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

from extract import FIELDS, VALIDATOR, extract_profile

RESULTS_DIR = Path(__file__).parent / "results"
STRING_FIELDS = {"district", "neighborhood"}
SUFFIXES = (" mahallesi", " mah.", " mah", " ilçesi")


def norm_text(s: str) -> str:
    s = s.split("'")[0].split("’")[0]               # "Kadıköy'de" -> "Kadıköy"
    s = s.replace("I", "ı").replace("İ", "i").lower().strip()
    for suf in SUFFIXES:
        if s.endswith(suf):
            s = s[: -len(suf)].strip()
    return s


def field_equal(field: str, pred, exp) -> bool:
    if pred is None or exp is None:
        return pred is None and exp is None
    if isinstance(pred, bool) or isinstance(exp, bool):   # Python'da True == 1, ayrı kontrol
        return pred is exp
    if field in STRING_FIELDS:
        return norm_text(pred) == norm_text(exp)
    if field == "pets":
        return sorted(pred) == sorted(exp)
    return pred == exp


def load_test_set(path: Path) -> list[dict]:
    items = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        item = json.loads(line)
        errors = list(VALIDATOR.iter_errors(item["expected"]))
        if errors:
            sys.exit(f"Test seti satır {line_no} ({item.get('id')}): expected şemaya uymuyor -> {errors[0].message}")
        items.append(item)
    return items


def evaluate_model(model: str, items: list[dict]) -> dict:
    print(f"\n=== {model} ===")
    print("Isınma çağrısı (model yükleme süresi ölçüme katılmasın)...")
    extract_profile("Tek başıma yaşıyorum.", model=model)

    per_field_correct = {f: 0 for f in FIELDS}
    hallucinations = 0      # beklenen null, model değer uydurmuş
    omissions = 0           # beklenen değer var, model null demiş
    wrong_values = 0        # ikisi de dolu ama farklı
    exact_matches = 0
    valid_count = 0
    latencies = []
    details = []
    error_rows = []

    for i, item in enumerate(items, 1):
        res = extract_profile(item["text"], model=model)
        latencies.append(res["latency_s"])
        pred = res["profile"] if res["valid"] else None
        exp = item["expected"]

        field_results = {}
        if pred is not None:
            valid_count += 1
            for f in FIELDS:
                ok = field_equal(f, pred.get(f), exp.get(f))
                field_results[f] = ok
                if ok:
                    per_field_correct[f] += 1
                    continue
                if exp.get(f) is None:
                    hallucinations += 1
                    kind = "hallucination"
                elif pred.get(f) is None:
                    omissions += 1
                    kind = "omission"
                else:
                    wrong_values += 1
                    kind = "wrong_value"
                error_rows.append({
                    "id": item["id"], "field": f, "kind": kind,
                    "expected": json.dumps(exp.get(f), ensure_ascii=False),
                    "predicted": json.dumps(pred.get(f), ensure_ascii=False),
                    "text": item["text"],
                })
            if all(field_results.values()):
                exact_matches += 1
        else:
            error_rows.append({
                "id": item["id"], "field": "(tümü)", "kind": "invalid_output",
                "expected": "", "predicted": res["error"] or "", "text": item["text"],
            })

        wrong = [f for f, ok in field_results.items() if not ok]
        status = "GEÇERSİZ" if pred is None else ("TAM" if not wrong else f"{len(wrong)} hata: {', '.join(wrong)}")
        print(f"[{i:>2}/{len(items)}] {item['id']:<6} {res['latency_s']:>5.1f}s  {status}")

        details.append({
            "id": item["id"], "text": item["text"], "expected": exp, "predicted": res["profile"],
            "valid": res["valid"], "error": res["error"], "latency_s": res["latency_s"],
            "field_results": field_results, "warnings": res["warnings"],
            "model_profile": res.get("model_profile"), "code_fixed_fields": res.get("code_fixed_fields", []),
        })

    n = len(items)
    total_fields = n * len(FIELDS)   # geçersiz çıktının tüm alanları yanlış sayılır
    summary = {
        "model": model,
        "n_items": n,
        "json_valid_rate": round(valid_count / n, 4),
        "field_accuracy": round(sum(per_field_correct.values()) / total_fields, 4),
        "exact_match_rate": round(exact_matches / n, 4),
        "hallucination_count": hallucinations,
        "omission_count": omissions,
        "wrong_value_count": wrong_values,
        "per_field_accuracy": {f: round(c / n, 4) for f, c in per_field_correct.items()},
        "latency_avg_s": round(statistics.mean(latencies), 2),
        "latency_max_s": round(max(latencies), 2),
    }
    return {"summary": summary, "details": details, "error_rows": error_rows}


def save_results(model: str, result: dict, test_path: Path) -> tuple[Path, Path]:
    RESULTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe = model.replace(":", "-").replace("/", "-")
    json_path = RESULTS_DIR / f"{safe}_{stamp}.json"
    csv_path = RESULTS_DIR / f"{safe}_{stamp}_errors.csv"

    json_path.write_text(json.dumps(
        {"test_set": str(test_path), "summary": result["summary"], "details": result["details"]},
        ensure_ascii=False, indent=2,
    ), encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: Excel Türkçe karakterleri doğru açar
        writer = csv.DictWriter(f, fieldnames=["id", "field", "kind", "expected", "predicted", "text"])
        writer.writeheader()
        writer.writerows(result["error_rows"])
    return json_path, csv_path


def print_summary(s: dict):
    print(f"\n--- Özet: {s['model']} ({s['n_items']} hane) ---")
    print(f"Geçerli JSON         : %{s['json_valid_rate'] * 100:.1f}")
    print(f"Alan doğruluğu       : %{s['field_accuracy'] * 100:.1f}")
    print(f"Tam doğru profil     : %{s['exact_match_rate'] * 100:.1f}")
    print(f"Uydurma (halüsinasyon): {s['hallucination_count']}")
    print(f"Kaçırma (null dedi)   : {s['omission_count']}")
    print(f"Yanlış değer          : {s['wrong_value_count']}")
    print(f"Süre ort / maks      : {s['latency_avg_s']}s / {s['latency_max_s']}s")
    print("Alan bazında:")
    for f, acc in sorted(s["per_field_accuracy"].items(), key=lambda kv: kv[1]):
        print(f"  {f:<20} %{acc * 100:5.1f}")


def print_comparison(summaries: list[dict]):
    if len(summaries) < 2:
        return
    print("\n=== Model karşılaştırma ===")
    print(f"{'model':<16}{'json%':>8}{'alan%':>8}{'tam%':>8}{'uydurma':>9}{'ort s':>8}")
    for s in summaries:
        print(f"{s['model']:<16}{s['json_valid_rate'] * 100:>8.1f}{s['field_accuracy'] * 100:>8.1f}"
              f"{s['exact_match_rate'] * 100:>8.1f}{s['hallucination_count']:>9}{s['latency_avg_s']:>8.2f}")


def main():
    parser = argparse.ArgumentParser(description="Hane profili çıkarma doğruluk testi.")
    parser.add_argument("test_set", type=Path)
    parser.add_argument("--models", nargs="+", default=["qwen2.5:3b"])
    parser.add_argument("--limit", type=int, default=None, help="Sadece ilk N haneyi test et.")
    args = parser.parse_args()

    items = load_test_set(args.test_set)
    if args.limit:
        items = items[: args.limit]
    print(f"{len(items)} hane yüklendi: {args.test_set}")

    summaries = []
    for model in args.models:
        result = evaluate_model(model, items)
        json_path, csv_path = save_results(model, result, args.test_set)
        print_summary(result["summary"])
        print(f"Kaydedildi: {json_path}\n            {csv_path}")
        summaries.append(result["summary"])

    print_comparison(summaries)


if __name__ == "__main__":
    main()