"""
DepremHazır İstanbul — Hane ihtiyaç profili çıkarma (Ollama)

Kullanım:
    python extract.py "Eşim, ben ve 2 yaşındaki kızımla 5. katta oturuyoruz"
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
Kullanıcı hanesini Türkçe anlatır. Sen YALNIZCA metinde açıkça yazan bilgileri JSON olarak çıkarırsın.

GENEL KURALLAR
- Emin değilsen null yaz. Yaş tahmin etme, hastalık tanısı koyma, kişi sayısı uydurma.
- Yazım hatalarını anlamına göre oku ("kaliyorum" = kalıyorum, "yasinda" = yaşında).
- false yalnızca metin bunu açıkça söylüyorsa ya da evdeki herkes bilinip hiçbiri o duruma uymuyorsa yazılır.
- Yaş grubu ve ihtiyaç alanları evde sürekli yaşayanları VE ara sıra kalanları kapsar.

ALANLAR
household_size: Evde SÜREKLİ yaşayan kişi sayısı. Anlatan kişi evde yaşıyorsa dahil.
  Ara sıra kalanlar ve başka evde yaşayanlar dahil değil. Anlatan kişi başka evde yaşıyorsa onu sayma.
  "Sanırım", "galiba", "kalabalık" gibi kesin olmayan ifadelerde null.
has_infant: 0-2 yaş (2 dahil) ya da "bebek" denen biri varsa true.
has_child: 3-17 yaş ya da "çocuk/çocuklar" denen biri varsa true.
has_elderly: 65 yaş ve üstü ya da "yaşlı", "dede", "nine", "babaanne", "anneanne" denen biri varsa true.
  Yaşı verilmeyen anne, baba, kayınvalide, eş için null.
  Yaş grupları için false: evdeki herkesin kim olduğu biliniyor ve hiçbiri o gruba girmiyor.
  Yaşı belirsiz kardeş, oğul veya kız varsa has_infant ve has_child null olur.
has_occasional_members: Ara sıra kalan, gelip giden biri varsa true. Değinilmemişse null.
pregnant: Hamile biri varsa true.
mobility_impaired: Yürüme güçlüğü, yürümek için baston, yürüteç, tekerlekli sandalye, merdiven çıkamama,
  yatağa bağlılık. Görme engelli kişinin bastonu bu alana girmez.
sensory_impaired: İşitme cihazı, işitme kaybı, işaret dili, görme engeli, iyi görememe.
other_special_needs: Kullanıcı özel gereksinim, gelişimsel fark ya da ses/kalabalık gibi şeylerle zorlanma
  belirtmişse true. Tanı yazma.
takes_medication: İlaç, insülin, sprey kullanan biri varsa true (düzenli ya da ara sıra).
  "İlaç kullanmıyorum" / "kimse ilaç kullanmıyor" -> false.
  Sadece hastalık adı geçip ilaç söylenmemişse ("astımı var") null.
power_or_treatment_dependent: Oksijen cihazı, solunum cihazı, diyaliz gibi elektriğe ya da tedavi merkezine
  bağımlı biri varsa true. İnsülin ve diğer ilaçlar bu alana değil takes_medication alanına girer.
special_diet: Gıda alerjisi, çölyak/glutensiz, özel mama, özel beslenme varsa true.
  Normal bebek maması ve evcil hayvanın maması sayılmaz.
pets: kedi -> "cat", köpek -> "dog", kuş -> "bird", balık -> "fish", diğer -> "other".
  Hiç değinilmemişse null. "Evcil hayvanımız yok" -> []. "Köpek yok, kedimiz var" -> ["cat"].
floor: Oturulan kat. Zemin/giriş = 0, bodrum = -1. "2+1" oda sayısıdır, kat değildir.
"""

# Üç örnek. Bu metinler test setinde OLMAMALI.
FEW_SHOT = [
    (
        "Ben, eşim, 3 yaşındaki oğlumuz ve 68 yaşındaki kayınpederim birlikte yaşıyoruz. "
        "Kayınpederim yürüteçle yürüyor ve her gün tansiyon ilacı içiyor. 4. kattayız, evcil hayvanımız yok.",
        {
            "household_size": 4, "has_infant": False, "has_child": True, "has_elderly": True,
            "has_occasional_members": None, "pregnant": None, "mobility_impaired": True,
            "sensory_impaired": None, "other_special_needs": None, "takes_medication": True,
            "power_or_treatment_dependent": None, "special_diet": None, "pets": [], "floor": 4,
        },
    ),
    (
        "Kız arkadaşımla yaşıyorum. Hafta sonları 9 yaşındaki yeğenim de bize geliyor. "
        "Kız arkadaşım laktoz yüzünden süt ürünleri yiyemiyor. Bir kedimiz var.",
        {
            "household_size": 2, "has_infant": False, "has_child": True, "has_elderly": None,
            "has_occasional_members": True, "pregnant": None, "mobility_impaired": None,
            "sensory_impaired": None, "other_special_needs": None, "takes_medication": None,
            "power_or_treatment_dependent": None, "special_diet": True, "pets": ["cat"], "floor": None,
        },
    ),
    (
        "galiba 5-6 kişi oluyoruz kuzenler gelip gidiyor. babam evde solunum cihazına bağlı, "
        "annem hiç ilaç kullanmıyor. zemin kattayız",
        {
            "household_size": None, "has_infant": None, "has_child": None, "has_elderly": None,
            "has_occasional_members": True, "pregnant": None, "mobility_impaired": None,
            "sensory_impaired": None, "other_special_needs": None, "takes_medication": None,
            "power_or_treatment_dependent": True, "special_diet": None, "pets": None, "floor": 0,
        },
    ),
]


def build_messages(text: str) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for example_text, example_json in FEW_SHOT:
        messages.append({"role": "user", "content": example_text})
        messages.append({"role": "assistant", "content": json.dumps(example_json, ensure_ascii=False)})
    messages.append({"role": "user", "content": text.strip()})
    return messages


def missing_fields(profile: dict) -> list[str]:
    """null kalan alanlar -> uygulamada kullanıcıya sorulacak sorular. LLM'e değil koda yaptırıyoruz."""
    return [f for f in FIELDS if profile.get(f) is None]


def sanity_warnings(profile: dict) -> list[str]:
    """Şemanın yakalayamadığı mantık tutarsızlıkları (kullanıcıya teyit sorusu olarak dönebilir)."""
    warnings = []
    size = profile.get("household_size")
    if size == 1 and profile.get("has_occasional_members") is not True:
        groups = [g for g in ("has_infant", "has_child") if profile.get(g) is True]
        if groups:
            warnings.append(f"tek kişilik hanede {', '.join(groups)} true")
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
            "latency_s": round(time.perf_counter() - start, 3), "missing_fields": [], "warnings": [], "raw": "",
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

    result["profile"] = profile
    result["valid"] = True
    result["missing_fields"] = missing_fields(profile)
    result["warnings"] = sanity_warnings(profile)
    return result


def main():
    parser = argparse.ArgumentParser(description="Hane metninden ihtiyaç profili çıkar (Ollama).")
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