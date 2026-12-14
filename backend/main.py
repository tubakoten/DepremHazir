"""
DepremHazır İstanbul — API (FastAPI)

Çalıştırma (backend/ klasöründe):
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload
Belgeler: http://localhost:8000/docs
"""

import logging
import math
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

import hane
import kaynaklar
import veri
from modeller import (
    Coordinate,
    HaneCikarimSonucu,
    HaneCikarIstek,
    Ilce,
    KaynakAramaIstek,
    KaynakAramaSonucu,
    Mahalle,
    MahalleRisk,
    MahalleSiniri,
    Saglik,
    ToplanmaAlani,
)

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
    if DB.toplanma:
        log.info("Toplanma alanı: %d (koordinatlı, tekrarsız).", len(DB.toplanma))
    else:
        log.warning("Toplanma alanı yok: önce `python data/scripts/geocode_toplanma.py` çalıştırın.")
    if DB.eslesmeyen:
        log.info("UAVT ile İBB'ye bağlanamayan %d mahalle: %s", len(DB.eslesmeyen), "; ".join(DB.eslesmeyen))
    hane.modeli_isit()
    kaynaklar.hazirla()
    yield


app = FastAPI(
    title="DepremHazır İstanbul API",
    version="0.1.0",
    description="İlçe, mahalle, İBB 2020 deprem senaryosu, hane profili çıkarma ve AFAD kaynaklarında arama. Alan adları mobile/src/data/types.ts ile aynıdır.",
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


def mesafe_m(a: Coordinate, b: Coordinate) -> float:
    """Kuş uçuşu mesafe (haversine, metre)."""
    r = 6_371_000
    f1, f2 = math.radians(a.latitude), math.radians(b.latitude)
    df, dl = f2 - f1, math.radians(b.longitude - a.longitude)
    h = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


@app.get("/mahalleler/{mahalleId}/toplanma-alanlari", response_model=list[ToplanmaAlani], tags=["toplanma"])
def toplanma_alanlari(
    mahalleId: str,
    lat: float | None = Query(None, ge=-90, le=90, description="Kullanıcının enlemi (lon ile birlikte)"),
    lon: float | None = Query(None, ge=-180, le=180, description="Kullanıcının boylamı (lat ile birlikte)"),
    limit: int = Query(3, ge=1, le=20),
):
    """
    Mahalle merkezine (ya da lat/lon verilirse kullanıcının konumuna) kuş uçuşu en yakın toplanma alanları.
    Komşu mahalledeki bir alan daha yakınsa o da gelir (mahalleAd ile belirtilir).
    Yalnızca pilot ilçelerde veri var; diğer mahallelerde [] döner. Yürüme rotası ayrı iş.
    """
    m = _mahalle(mahalleId)
    if (lat is None) != (lon is None):
        raise HTTPException(422, detail="lat ve lon birlikte verilmeli.")
    if m.merkez is None:  # pilot dışı: bu mahalle için toplanma verisi yok
        return []
    ref = Coordinate(latitude=lat, longitude=lon) if lat is not None else m.merkez
    sirali = sorted(((mesafe_m(ref, a.konum), a) for a in DB.toplanma if a.konum), key=lambda x: x[0])
    return [a.model_copy(update={"mesafeM": round(d)}) for d, a in sirali[:limit]]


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


@app.post(
    "/kaynaklar/ara",
    response_model=KaynakAramaSonucu,
    tags=["kaynaklar"],
    responses={503: {"description": "Kaynak parçaları yok"}},
)
def kaynaklarda_ara(istek: KaynakAramaIstek):
    """
    AFAD belgelerinde soruya en yakın parçalar (belge + sayfa ile). Asistan (#13) ve kişisel plan (#14) için.
    POST: soru sağlık bilgisi içerebilir, URL'ye / erişim kaydına girmesin. Soru loglanmaz.
    Varsayılan yönteme ulaşılamazsa bm25 ile aranır ("yedek": true).
    """
    try:
        return kaynaklar.ara(istek.soru, istek.k)
    except kaynaklar.KaynakHatasi as e:
        raise HTTPException(e.status, detail=e.mesaj) from None
