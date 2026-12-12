"""
DepremHazır İstanbul — API (FastAPI)

Çalıştırma (backend/ klasöründe):
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload
Belgeler: http://localhost:8000/docs
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import hane
import veri
from modeller import HaneCikarimSonucu, HaneCikarIstek, Ilce, Mahalle, MahalleRisk, MahalleSiniri, Saglik

log = logging.getLogger("uvicorn.error")
DB: veri.Veri


@asynccontextmanager
async def lifespan(_: FastAPI):
    global DB
    DB = veri.yukle()
    log.info(
        "Veri yüklendi: %d ilçe, %d mahalle, %d mahallede İBB senaryo verisi var.",
        len(DB.ilceler),
        len(DB.mahalleler),
        len(DB.riskler),
    )
    if DB.puanli:
        log.info("Risk puanı: %d mahallede var (data/processed/mahalle_risk.csv).", DB.puanli)
    else:
        log.warning("Risk puanı yok: önce `python data/scripts/risk_score.py` çalıştırın. riskSinifi null dönecek.")
    log.info("Mahalle sınırı: %d poligon (OSM).", sum(len(v) for v in DB.sinirlar.values()))
    if DB.eslesmeyen:
        log.info("UAVT ile İBB'ye bağlanamayan %d mahalle: %s", len(DB.eslesmeyen), "; ".join(DB.eslesmeyen))
    hane.modeli_isit()
    yield


app = FastAPI(
    title="DepremHazır İstanbul API",
    version="0.1.0",
    description="İlçe, mahalle, İBB 2020 deprem senaryosu ve hane profili çıkarma. Alan adları mobile/src/data/types.ts ile aynıdır.",
    lifespan=lifespan,
)

# Geliştirme için her yerden erişime açık. Yayına çıkarken kısıtlanmalı.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])


def _mahalle(mahalle_id: str) -> Mahalle:
    m = DB.mahalleler.get(mahalle_id)
    if m is None:
        raise HTTPException(404, detail=f"Mahalle bulunamadı: {mahalle_id}")
    return m


@app.get("/", response_model=Saglik, tags=["sistem"])
def saglik():
    return Saglik(
        durum="ok",
        ilceSayisi=len(DB.ilceler),
        mahalleSayisi=len(DB.mahalleler),
        riskVerisiOlanMahalle=len(DB.riskler),
    )


@app.get("/ilceler", response_model=list[Ilce], tags=["konum"])
def ilceler():
    return DB.ilceler


@app.get("/ilceler/{ilceId}/mahalleler", response_model=list[Mahalle], tags=["konum"])
def ilce_mahalleleri(ilceId: str):
    liste = DB.ilce_mahalleleri.get(ilceId)
    if liste is None:
        raise HTTPException(404, detail=f"İlçe bulunamadı: {ilceId}")
    return liste


@app.get("/ilceler/{ilceId}/mahalle-sinirlari", response_model=list[MahalleSiniri], tags=["konum"])
def ilce_sinirlari(ilceId: str):
    """Haritada boyanacak mahalle poligonları. Şimdilik yalnızca pilot ilçelerde dolu, diğerlerinde []."""
    liste = DB.sinirlar.get(ilceId)
    if liste is None:
        raise HTTPException(404, detail=f"İlçe bulunamadı: {ilceId}")
    return liste


@app.get("/mahalleler/{mahalleId}", response_model=Mahalle, tags=["konum"])
def mahalle(mahalleId: str):
    return _mahalle(mahalleId)


@app.get("/mahalleler/{mahalleId}/risk", response_model=MahalleRisk, tags=["risk"])
def mahalle_riski(mahalleId: str):
    m = _mahalle(mahalleId)
    r = DB.riskler.get(mahalleId)
    if r is None:
        raise HTTPException(
            404,
            detail=f"{m.ad} için İBB 2020 senaryo kaydı UAVT koduyla eşleşmedi; senaryo verisi gösterilemiyor.",
        )
    return r


@app.post(
    "/hane/cikar",
    response_model=HaneCikarimSonucu,
    tags=["hane"],
    responses={502: {"description": "Model geçersiz çıktı verdi"}, 503: {"description": "Ollama kapalı / zaman aşımı"}},
)
def hane_cikar(istek: HaneCikarIstek):
    # Senkron "def": FastAPI bunu ayrı iş parçacığında çalıştırır, Ollama beklerken diğer istekler engellenmez.
    try:
        return hane.cikar(istek.metin)
    except hane.HaneHatasi as e:
        raise HTTPException(e.status, detail=e.mesaj) from None
