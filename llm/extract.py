"""
DepremHazır İstanbul — Hane profili çıkarma (Ollama)

Kullanım:
    python extract.py "Eşim, ben ve 2 çocuğumuzla Kadıköy'de oturuyoruz..."
    python extract.py --model llama3.2:3b "metin"
    echo "metin" | python extract.py

Gerekenler:
    ollama pull qwen2.5:3b
    pip install requests jsonschema
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests
from jsonschema import Draft202012Validator

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
DEFAULT_MODEL = "qwen2.5:3b"

SCHEMA_PATH = Path(__file__).parent / "household_profile.schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA)
FIELDS = list(SCHEMA["properties"].keys())

SYSTEM_PROMPT = """Sen bir deprem hazırlık uygulaması için bilgi çıkarıcısın.
Kullanıcı hanesini Türkçe anlatır. Sen YALNIZCA metinde açıkça geçen bilgileri JSON olarak çıkarırsın.

KURALLAR
1. Metinde geçmeyen her alan için null yaz. Asla tahmin etme, varsayım yapma.
2. Kişi sayıları:
   - infants: 0-2 yaş, children: 3-17 yaş, adults: 18-64 yaş, elderly: 65 yaş ve üstü.
   - "X aylık" her zaman bebektir -> infants. ("6 aylık kızım" = 1 infant, yetişkin DEĞİL.)
   - Anlatan kişi ("ben") her zaman haneye dahildir. Yaşı verilmemişse adults'a say.
   - Yaşı verilmemişse: "bebek" -> infants; "çocuğum/oğlum/kızım" -> children;
     "eşim/annem/babam/kardeşim" -> adults; "dedem/ninem/babaannem/anneannem" -> elderly.
   - Metinde adı geçen ve evde yaşayan herkesi say ("annem hamile" -> anne de haneye dahil).
   - Hane kişileri anlatılmışsa, o gruptan kimse yoksa 0 yaz.
   - Hane kişileri hiç anlatılmamışsa dört sayı alanı da null olur.
3. pregnant, mobility_impaired, chronic_illness, regular_medication:
   - Metinde böyle biri varsa true.
   - Tüm hane için "yok" denmişse false. ("Sağlık sorunum yok" + tek başına yaşıyor -> chronic_illness,
     mobility_impaired, regular_medication false. "Kimse hasta değil" -> chronic_illness false.)
   - Sadece bir kişi için "yok" denmiş ama başkaları da varsa null.
   - Hiç değinilmemişse null.
   - Tek başına yaşayan biri hamilelikten söz etmemişse pregnant null kalır.
   - Baston, yürüteç, tekerlekli sandalye, yatağa bağlı -> mobility_impaired true.
4. pets: kedi->"cat", köpek->"dog", kuş->"bird", diğer->"other".
   Hiç değinilmemişse null. "Evcil hayvanımız yok" denmişse [].
5. district: sadece ilçe adı, baş harfi büyük ("Kadıköy"). Metinde küçük harfle ya da
   "avcılar tarafında", "şişli civarında" gibi yazılsa da ilçeyi çıkar -> "Avcılar", "Şişli".
   neighborhood: sadece mahalle adı, "Mahallesi" eki olmadan ("Moda").
6. floor: zemin/giriş kat = 0, bodrum = -1. building_floors: binanın toplam kat sayısı.
7. building_year: sadece kesin yıl verilmişse. "Eski bina", "90'lar" gibi belirsizse null.
8. has_car: araba/araç varsa true, "arabamız yok" denmişse false, değinilmemişse null.
"""

# İki örnek: biri dolu, biri eksik/belirsiz. Bu metinleri test setine KOYMAYIN.
FEW_SHOT = [
    (
        "Eşim, ben ve 4 yaşındaki kızımızla Bakırköy Zeytinlik Mahallesi'nde oturuyoruz. "
        "6 katlı binanın 2. katındayız, bina 1995 yapımı. Bir kedimiz var. "
        "Eşim diyabet hastası, insülin kullanıyor. Arabamız yok.",
        {
            "adults": 2, "elderly": 0, "children": 1, "infants": 0,
            "pregnant": None, "mobility_impaired": None,
            "chronic_illness": True, "regular_medication": True,
            "pets": ["cat"], "district": "Bakırköy", "neighborhood": "Zeytinlik",
            "building_floors": 6, "floor": 2, "building_year": 1995, "has_car": False,
        },
    ),
    (
        "Annemle yaşıyorum, o 72 yaşında ve bastonla yürüyor. Üsküdar'dayız, giriş kattayız.",
        {
            "adults": 1, "elderly": 1, "children": 0, "infants": 0,
            "pregnant": None, "mobility_impaired": True,
            "chronic_illness": None, "regular_medication": None,
            "pets": None, "district": "Üsküdar", "neighborhood": None,
            "building_floors": None, "floor": 0, "building_year": None, "has_car": None,
        },
    ),
    (
        "eşimle ve 9 aylık oğlumuzla bahçelievler civarında oturuyoruz. "
        "kimsenin kronik hastalığı yok, düzenli ilaç kullanan da yok. evcil hayvanımız yok.",
        {
            "adults": 2, "elderly": 0, "children": 0, "infants": 1,
            "pregnant": None, "mobility_impaired": None,
            "chronic_illness": False, "regular_medication": False,
            "pets": [], "district": "Bahçelievler", "neighborhood": None,
            "building_floors": None, "floor": None, "building_year": None, "has_car": None,
        },
    ),
]

COUNT_FIELDS = ("adults", "elderly", "children", "infants")


def build_messages(text: str) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for example_text, example_json in FEW_SHOT:
        messages.append({"role": "user", "content": example_text})
        messages.append({"role": "assistant", "content": json.dumps(example_json, ensure_ascii=False)})
    messages.append({"role": "user", "content": text.strip()})
    return messages


def fill_zero_counts(profile: dict) -> list[str]:
    """
    Kural 2'yi kodla garanti et: kişi sayılarından en az biri doluysa hane anlatılmış demektir,
    null kalan yaş gruplarına 0 yaz. 3B model bunu tutarlı yapamıyor; kod kesin yapar.
    Dönüş: düzeltilen alanlar (raporda 'kodla düzeltildi' diye ayrı gösterebilmek için).
    """
    if all(profile.get(f) is None for f in COUNT_FIELDS):
        return []
    fixed = [f for f in COUNT_FIELDS if profile.get(f) is None]
    for f in fixed:
        profile[f] = 0
    return fixed


def missing_fields(profile: dict) -> list[str]:
    """null kalan alanlar -> uygulamada kullanıcıya sorulacak sorular. LLM'e değil koda yaptırıyoruz."""
    return [f for f in FIELDS if profile.get(f) is None]


def sanity_warnings(profile: dict) -> list[str]:
    """Şemanın yakalayamadığı mantık hataları."""
    warnings = []
    floors, floor = profile.get("building_floors"), profile.get("floor")
    if floors is not None and floor is not None and floor >= floors:
        warnings.append(f"floor ({floor}) >= building_floors ({floors})")
    counts = [profile.get(k) for k in ("adults", "elderly", "children", "infants")]
    if all(c is not None for c in counts) and sum(counts) == 0:
        warnings.append("hane kişi sayısı toplamı 0")
    return warnings


def extract_profile(text: str, model: str = DEFAULT_MODEL, timeout: int = 180) -> dict:
    """
    Dönüş:
      {
        "profile": dict | None,
        "valid": bool,           # JSON parse + şema geçti mi
        "error": str | None,
        "latency_s": float,
        "missing_fields": list[str],
        "warnings": list[str],
        "raw": str
      }
    """
    payload = {
        "model": model,
        "messages": build_messages(text),
        "format": SCHEMA,           # Ollama structured output: çıktıyı şemaya zorlar
        "stream": False,
        "keep_alive": "10m",
        "options": {
            "temperature": 0,       # tekrarlanabilir sonuç
            "num_ctx": 4096,        # 8 GB RAM için yeterli ve hafif
        },
    }

    start = time.perf_counter()
    try:
        resp = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as e:
        return {
            "profile": None, "valid": False, "error": f"ollama_error: {e}",
            "latency_s": time.perf_counter() - start, "missing_fields": [], "warnings": [], "raw": "",
        }
    latency = time.perf_counter() - start

    raw = resp.json().get("message", {}).get("content", "")
    result = {
        "profile": None, "valid": False, "error": None,
        "latency_s": round(latency, 3), "missing_fields": [], "warnings": [], "raw": raw,
    }

    try:
        profile = json.loads(raw)
    except json.JSONDecodeError as e:
        result["error"] = f"json_parse_error: {e}"
        return result

    errors = sorted(VALIDATOR.iter_errors(profile), key=lambda err: list(err.path))
    if errors:
        result["error"] = "schema_error: " + "; ".join(
            f"{'/'.join(map(str, err.path)) or '(root)'}: {err.message}" for err in errors
        )
        result["profile"] = profile
        return result

    result["model_profile"] = json.loads(raw)          # düzeltme öncesi ham model çıktısı
    result["code_fixed_fields"] = fill_zero_counts(profile)
    result["profile"] = profile
    result["valid"] = True
    result["missing_fields"] = missing_fields(profile)
    result["warnings"] = sanity_warnings(profile)
    return result


def main():
    parser = argparse.ArgumentParser(description="Hane metninden profil çıkar (Ollama).")
    parser.add_argument("text", nargs="?", help="Hane açıklaması. Verilmezse stdin'den okunur.")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args()

    text = args.text if args.text else sys.stdin.read()
    if not text.strip():
        parser.error("Metin boş.")

    result = extract_profile(text, model=args.model)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["valid"] else 1)


if __name__ == "__main__":
    main()