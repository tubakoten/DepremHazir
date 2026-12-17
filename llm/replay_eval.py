"""
Kayıtlı LLM çıktılarıyla yeniden puanlama (Ollama gerekmez).

Hibrit yöntemlerde LLM çağrısı aynıdır; yöntemler yalnızca LLM çıktısından SONRAKİ kodda ayrılır
(ör. hybrid = v3, hybrid_v4 = v3 + pets/floor/special_diet kuralları). temperature=0 olduğu için aynı metne aynı
LLM çıktısı gelir. Bu yüzden evaluate.py'nin kaydettiği `llm_output` alanından yeni kodu birebir ölçebiliriz.

Puanlama evaluate.py'nin kendisiyle yapılır (aynı ölçütler, aynı özet).

Kullanım (llm/ içinde):
    python replay_eval.py results/qwen2.5-3b_hybrid_20261130_173207.json --modes hybrid hybrid_v4
    python replay_eval.py <sonuç.json> --modes hybrid hybrid_v4 --save   # results/ altına yeni sonuç dosyası yazar

Önce şunu kontrol eder: kayıtlı dosyadaki tahminler, bugünkü `hybrid` koduyla aynı mı? Değilse durur
(dosya başka bir kod sürümüne ait demektir).
"""

import argparse
import json
import sys
from pathlib import Path

import evaluate
import extract as X


def kayitli_cikti(path: Path) -> tuple[dict, dict]:
    d = json.loads(path.read_text(encoding="utf-8"))
    return d, {it["text"]: it for it in d["details"]}


def replay_fn(kayit: dict):
    """evaluate.extract_profile yerine geçer: LLM'e gitmez, kayıtlı çıktıyı verilen yöntemin koduyla işler."""

    def extract_profile(text, model=None, mode=X.DEFAULT_MODE, timeout=None):
        if text not in kayit:  # evaluate.py'nin ısınma çağrısı
            return {"profile": None, "valid": False, "error": "replay: kayıt yok", "latency_s": 0.0}
        it = kayit[text]
        res = {
            "profile": None, "llm_output": it.get("llm_output"), "clean_members": None, "corrections": [],
            "valid": False, "error": it.get("error"), "latency_s": it.get("latency_s", 0.0),
            "missing_fields": [], "warnings": [], "raw": "",
        }
        if not it["valid"] or it.get("llm_output") is None:
            return res  # LLM çıktısı geçersizdi: her yöntemde geçersiz
        profil, temiz, notlar = X.derive_profile(it["llm_output"], text)
        if mode == "hybrid_v4":
            profil, ek = X.apply_v4_rules(profil, text)
            notlar = notlar + ek
        err = X.schema_errors(X.VALIDATOR, profil)
        res.update(clean_members=temiz, corrections=notlar, profile=profil)
        if err:
            res["error"] = "schema_error: " + err
            return res
        res.update(valid=True, error=None, missing_fields=X.missing_fields(profil), warnings=X.sanity_warnings(profil))
        return res

    return extract_profile


def main():
    ap = argparse.ArgumentParser(description="Kayıtlı LLM çıktılarıyla hibrit yöntemleri yeniden puanla.")
    ap.add_argument("sonuc", type=Path, help="evaluate.py'nin yazdığı hibrit sonuç JSON'u")
    ap.add_argument("--modes", nargs="+", default=["hybrid", "hybrid_v4"], choices=X.HYBRID_MODES)
    ap.add_argument("--save", action="store_true", help="Her yöntem için results/ altına sonuç dosyası yaz")
    args = ap.parse_args()

    d, kayit = kayitli_cikti(args.sonuc)
    if d["summary"].get("mode") != "hybrid":
        sys.exit("Bu dosya hibrit yöntemle üretilmemiş; LLM ara çıktısı yok.")
    # Dosya bugünkü v3 koduna mı ait?
    uyusmayan = [
        it["id"] for it in d["details"]
        if it["valid"] and X.derive_profile(it["llm_output"], it["text"])[0] != it["predicted"]
    ]
    if uyusmayan:
        sys.exit(f"Kayıtlı tahminler bugünkü hybrid koduyla aynı değil ({len(uyusmayan)} hane: {uyusmayan[:5]}…)")

    test_path = Path(d["test_set"])
    items = evaluate.load_test_set(test_path if test_path.is_absolute() else Path(__file__).parent / test_path)
    model = d["summary"]["model"]
    evaluate.extract_profile = replay_fn(kayit)

    ozetler = []
    for mode in args.modes:
        sonuc = evaluate.evaluate_model(model, items, mode)
        sonuc["summary"]["replay_of"] = args.sonuc.name
        evaluate.print_summary(sonuc["summary"])
        ozetler.append(sonuc["summary"])
        if args.save:
            yollar = evaluate.save_results(model, mode, sonuc, test_path)
            print("Yazıldı:", *yollar)
    evaluate.print_comparison(ozetler)
    print("\nAlan bazında (dolu doğruluk / uydurma):")
    for f in ("pets", "floor", "special_diet"):
        print(f"  {f:<14}" + "".join(
            f"  {s['mode']}: {evaluate.fmt(s['per_field'][f]['filled_accuracy'])} / "
            f"{evaluate.fmt(s['per_field'][f]['hallucination_rate'])}" for s in ozetler))


if __name__ == "__main__":
    main()
