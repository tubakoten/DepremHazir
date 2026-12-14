"""
AFAD kaynaklarında arama (#15): rag/search.py'yi olduğu gibi çağırır, kopyalamaz.
Asistan (#13) ve kişisel plan (#14) cevaplarını bu parçalara dayandırır ve kaynak (belge + sayfa) gösterir.

  - Arama yöntemi: rag.search.DEFAULT_BACKEND (Gemini embedding, ölçümle seçildi). Gemini'ye ulaşılamazsa
    (anahtar / internet / indeks yok, hata) rag.search kendiliğinden bm25'e düşer; cevapta "yedek": true.
  - Parça vektörleri açılışta HESAPLANMAZ (Gemini ~3-4 dk). Önceden: python rag/search.py --indeks
  - "Ekip notu" parçaları (AFAD metni olmayan, ekibin PDF'e eklediği satır) ekipNotu=true ile işaretlenir;
    asistan bunları AFAD'ın sözü gibi sunmamalı.

GİZLİLİK: Soru sağlık bilgisi içerebilir. Soru loglanmaz, diske yazılmaz. Uç POST'tur ki soru URL'ye
(erişim kaydına) girmesin. Varsayılan yöntemde soru Gemini API'ye (Google) gider; ücretsiz katmanda
girdiler insan incelemesine açık olabilir (bkz. rag/README.md).
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from rag import search as rag  # noqa: E402  (rag/search.py; repo kökündeki .env'yi de okur)

log = logging.getLogger("uvicorn.error")


class KaynakHatasi(Exception):
    def __init__(self, status: int, mesaj: str):
        super().__init__(mesaj)
        self.status = status
        self.mesaj = mesaj


def varsayilan_yontem() -> str:
    return os.environ.get("RAG_BACKEND", rag.DEFAULT_BACKEND)


def ara(soru: str, k: int = 4) -> dict:
    """Dönüş: {"parcalar": [...], "aramaYontemi", "yedek"}. Hata → KaynakHatasi."""
    istenen = varsayilan_yontem()
    try:
        sonuclar = rag.search(soru, k=k)
    except FileNotFoundError:
        raise KaynakHatasi(503, "Kaynak parçaları bulunamadı (rag/data/chunks.jsonl).") from None
    kullanilan = sonuclar[0]["arka_uc"] if sonuclar else istenen
    return {
        "parcalar": [
            {
                "id": p["id"],
                "belge": p["belge"],
                "kurum": p["kurum"],
                "sayfa": p["sayfa"],
                "url": p["url"],
                "metin": p["metin"],
                "skor": p["skor"],
                "ekipNotu": p["kurum"] != "AFAD",
            }
            for p in sonuclar
        ],
        "aramaYontemi": kullanilan,
        "yedek": kullanilan != istenen,
    }


def hazirla() -> None:
    """Açılışta: parçaları ve bm25'i belleğe al (hızlı), embedding indeksinin durumunu logla (hesaplamaz)."""
    try:
        parca_sayisi = len(rag.load_chunks())
        rag.get_index(rag.FALLBACK_BACKEND)
    except FileNotFoundError:
        log.warning("AFAD kaynak parçaları yok (rag/data/chunks.jsonl). /kaynaklar/ara 503 dönecek.")
        return
    yontem = varsayilan_yontem()
    if rag.index_ready(yontem):
        log.info("AFAD kaynakları: %d parça, arama %s.", parca_sayisi, yontem)
    else:
        log.warning(
            "AFAD kaynakları: %d parça; %s indeksi hazır değil, arama %s ile yapılacak. "
            "Kurmak için (repo kökünde, .env'de GEMINI_API_KEY ile): python rag/search.py --indeks",
            parca_sayisi, yontem, rag.FALLBACK_BACKEND,
        )
