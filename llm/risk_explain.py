"""DepremHazir Istanbul - Gemini risk aciklamasi."""

import json
import os
import re
from pathlib import Path
from functools import lru_cache

import requests


HERE = Path(__file__).resolve().parent
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta"
)

# Risk kartı bu cevabı bekler. Gemini yavaşsa kart açıklamasız gösterilir
# (risk_explain None döner); kullanıcıyı 8 saniyeden fazla bekletmeyiz.
ZAMAN_ASIMI_S = 8

UYARI = (
    "Bu bilgi İBB 2020 deprem senaryosuna (gece) "
    "dayanır, deprem tahmini değildir."
)


def _load_dotenv():
    path = HERE.parent / ".env"

    if not path.exists():
        return

    for line in path.read_text(
        encoding="utf-8"
    ).splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        if "=" not in line:
            continue

        key, _, value = line.partition("=")

        os.environ.setdefault(
            key.strip(),
            value.strip().strip('"').strip("'")
        )


SYSTEM_PROMPT = """
Sen DepremHazir Istanbul uygulamasinin
risk aciklama asistanisin.

Kurallar:
- Sade ve anlasilir Turkce kullan.
- Tam olarak 3 cumle yaz.
- Sadece verilen verilere dayan.
- Sayi veya istatistik uydurma.
- Sayisal degerleri tekrar yazma.
- Goreli riskin Istanbul'daki mahallelere
  gore belirlendigini acikla.
- Ilce ortalamasi varsa mahalleyi onunla
  karsilastir.
- Ortalama yoksa karsilastirma uydurma.
- Korkutucu ifadeler kullanma.
- Binanin guvenli oldugunu iddia etme.
- Son cumlede tek bir somut hazirlik
  onerisi ver.
- Deprem tahmini yapma.
- Baslik veya liste kullanma.
- Uyari cumlesini ekleme.
"""


@lru_cache(maxsize=2048)
def _generate_cached(
    data_json: str,
    model: str
) -> str:

    api_key = os.environ.get("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("Gemini API key missing")

    url = (
        f"{GEMINI_URL}/models/"
        f"{model}:generateContent"
    )

    payload = {
        "systemInstruction": {
            "parts": [{"text": SYSTEM_PROMPT}]
        },
        "contents": [{
            "parts": [{"text": data_json}]
        }],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 1024
        }
    }

    response = requests.post(
        url,
        headers={
            "x-goog-api-key": api_key,
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=ZAMAN_ASIMI_S
    )

    response.raise_for_status()

    result = response.json()

    parts = result["candidates"][0]["content"]["parts"]

    text = " ".join(
        p.get("text", "")
        for p in parts
        if not p.get("thought", False)
    ).strip()

    if not text or re.search(r"\d", text):
        raise ValueError("Invalid risk explanation")

    return f"{text} {UYARI}"


def risk_explain(
    risk: dict,
    ilce_ortalamasi: float | None = None
) -> str | None:

    try:
        _load_dotenv()

        model = os.environ.get(
            "GEMINI_MODEL",
            "gemini-flash-lite-latest"
        )

        data = {
            "risk": risk,
            "ilce_ortalamasi": ilce_ortalamasi
        }

        data_json = json.dumps(
            data,
            ensure_ascii=False,
            sort_keys=True
        )

        return _generate_cached(data_json, model)

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        OSError
    ):
        return None
