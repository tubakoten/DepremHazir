"""
Hane profili çıkarma: llm/extract.py'yi (hibrit v3) olduğu gibi çağırır, kopyalamaz.
extract.py dondurulmuş durumda; buradaki kod yalnızca HTTP'ye uyarlama yapar:
  - Ollama kapalı / zaman aşımı → HaneHatasi(503)
  - Model geçersiz çıktı verdi → HaneHatasi(502)  (mobil "Formla doldur" seçeneği açar)
  - Uyarılar kullanıcıya gösterilecek Türkçe cümlelere çevrilir.

GİZLİLİK: Hane metni sağlık bilgisi içerebilir (KVKK özel nitelikli veri).
Metin loglanmaz, diske yazılmaz; yalnızca yerel Ollama'ya gönderilir.
"""

from __future__ import annotations

import logging
import os
import sys
import threading
from pathlib import Path

import requests

LLM_KLASORU = Path(__file__).resolve().parent.parent / "llm"
sys.path.insert(0, str(LLM_KLASORU))
import extract  # noqa: E402  (llm/extract.py)

log = logging.getLogger("uvicorn.error")

MODEL = os.environ.get("DEPREMHAZIR_MODEL", extract.DEFAULT_MODEL)
# hybrid_v4 (varsayılan) = v3 + pets/floor/special_diet kuralları (#25); ikinci ayrılmış sette doğrulandı
# (%70,7 dolu alan, belgeler/hane_profili_sonuclari.md). v3'e dönmek için .env: DEPREMHAZIR_HANE_YONTEM=hybrid
YONTEM = os.environ.get("DEPREMHAZIR_HANE_YONTEM", "hybrid_v4")
if YONTEM not in extract.HYBRID_MODES:
    raise ValueError(f"DEPREMHAZIR_HANE_YONTEM {extract.HYBRID_MODES} içinden biri olmalı: {YONTEM}")
ZAMAN_ASIMI_SN = int(os.environ.get("DEPREMHAZIR_LLM_TIMEOUT", "20"))


class HaneHatasi(Exception):
    def __init__(self, status: int, mesaj: str):
        super().__init__(mesaj)
        self.status = status
        self.mesaj = mesaj


_GRUP_ADI = {"has_infant": "bebek", "has_child": "çocuk"}


def _uyarilar(profil: dict) -> list[str]:
    """extract.sanity_warnings ile aynı kontrol, kullanıcıya gösterilecek dille."""
    uyarilar = []
    for ham in extract.sanity_warnings(profil):
        gruplar = [ad for alan, ad in _GRUP_ADI.items() if alan in ham]
        uyarilar.append(
            f"Tek kişilik hane yazdınız ama {' ve '.join(gruplar) or 'başka biri'} de var görünüyor. "
            "Kişi sayısını kontrol eder misiniz?"
        )
    return uyarilar


def cikar(metin: str) -> dict:
    """Dönüş: {"profil", "eksikAlanlar", "uyarilar", "sureSn", "model"}. Hata → HaneHatasi."""
    sonuc = extract.extract_profile(metin, model=MODEL, mode=YONTEM, timeout=ZAMAN_ASIMI_SN)

    if not sonuc["valid"]:
        hata = sonuc["error"] or ""
        # Metni değil, yalnızca hata türünü logla
        log.warning("Hane çıkarma başarısız (%s sn): %s", sonuc["latency_s"], hata.split(":")[0])
        if hata.startswith("ollama_error"):
            if "timed out" in hata or "Timeout" in hata:
                raise HaneHatasi(503, "Yapay zekâ servisi zamanında cevap vermedi. Tekrar deneyin ya da formla doldurun.")
            raise HaneHatasi(503, "Yapay zekâ servisi şu an kullanılamıyor.")
        raise HaneHatasi(502, "Metninizden bilgi çıkarılamadı. Formla doldurabilirsiniz.")

    return {
        "profil": sonuc["profile"],
        "eksikAlanlar": sonuc["missing_fields"],
        "uyarilar": _uyarilar(sonuc["profile"]),
        "sureSn": sonuc["latency_s"],
        "model": MODEL,
    }


def modeli_isit() -> None:
    """
    Açılışta modeli arka planda belleğe yükler; ilk istek 20 sn sınırına takılmasın.
    Ollama kapalıysa sessizce geçer. DEPREMHAZIR_OLLAMA_ISIT=0 ile kapatılır (testler).
    """
    if os.environ.get("DEPREMHAZIR_OLLAMA_ISIT", "1") == "0":
        return

    def _isit():
        try:
            requests.post(
                f"{extract.OLLAMA_URL}/api/generate",
                json={"model": MODEL, "prompt": "", "keep_alive": "30m"},
                timeout=120,
            ).raise_for_status()
            log.info("Ollama hazır: %s belleğe yüklendi.", MODEL)
        except requests.RequestException:
            log.warning(
                "Ollama'ya ulaşılamadı (%s). Hane çıkarma ucu 503 dönecek; `ollama serve` çalışıyor mu?",
                extract.OLLAMA_URL,
            )

    threading.Thread(target=_isit, daemon=True).start()
