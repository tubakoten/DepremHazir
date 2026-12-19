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
import risk_explain
import kaynaklar
import asistan
import veri
import yuruyus
from llm import kisisel_plan
from modeller import (
    AsistanIstek, AsistanCevap,
    Coordinate,
    HaneCikarimSonucu,
    HaneCikarIstek,
    Ilce,
    KaynakAramaIstek,
    KaynakAramaSonucu,
    Mahalle,
    MahalleRisk,
    MahalleSiniri,
    PlanIstek,
    PlanSonucu,
    Saglik,
    RotaIstek,
    RotaSonucu,
    ToplanmaAlani,
    YakinAlanIstek,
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
    yuruyus.yukle()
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
    return r.model_copy(update=mahalle_risk_aciklama(mahalleId))

@app.get("/mahalleler/{mahalleId}/risk/aciklama", tags=["risk"])
def mahalle_risk_aciklama(mahalleId: str):
    _mahalle(mahalleId)
    r = DB.riskler.get(mahalleId)
    if r is None:
        raise HTTPException(404, detail="Risk kaydi bulunamadi.")

    puanlar = [
        kayit.riskPuani
        for kayit in DB.riskler.values()
        if kayit.ibbKaydi.ilce == r.ibbKaydi.ilce
        and kayit.riskPuani is not None
    ]

    ilce_ortalamasi = (
        sum(puanlar) / len(puanlar)
        if puanlar else None
    )

    aciklama = risk_explain.risk_explain(
        r.model_dump(mode="json"),
        ilce_ortalamasi
    )

    return {"aciklama": aciklama}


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
    Mahalle merkezine (ya da lat/lon verilirse verilen noktaya) yürüyerek en yakın toplanma alanları
    (yürüme ağı yoksa kuş uçuşu). Bkz. _en_yakin.
    Kullanıcının kendi konumu için POST /toplanma-alanlari/yakin kullanın (lat/lon burada URL'ye ve erişim kaydına girer).
    Komşu mahalledeki bir alan daha yakınsa o da gelir (mahalleAd ile belirtilir).
    Yalnızca pilot ilçelerde veri var; diğer mahallelerde [] döner.
    """
    m = _mahalle(mahalleId)
    if (lat is None) != (lon is None):
        raise HTTPException(422, detail="lat ve lon birlikte verilmeli.")
    if m.merkez is None:  # pilot dışı: bu mahalle için toplanma verisi yok
        return []
    ref = Coordinate(latitude=lat, longitude=lon) if lat is not None else m.merkez
    return _en_yakin(ref, limit)


# Kullanıcı konumundan bu kadar uzaktaki alan "yakın" sayılmaz (ör. pilot ilçe dışında, şehir dışında).
# Pilot mahallelerde en uzak "en yakın alan" ~2 km (Büyükbakkalköy); 5 km bunu rahatça kapsıyor.
YAKIN_SINIR_M = 5000


# Yürüme mesafesi kuş uçuşu en yakın bu kadar aday için hesaplanır. Ölçüm (data/processed/rota_olcumu.md):
# 39 mahalle merkezinin hepsinde gerçek yürüme birincisi kuş uçuşu ilk 5'in içinde.
YURUME_ADAY = 5


def _en_yakin(ref: Coordinate, limit: int, sinir_m: float | None = None) -> list[ToplanmaAlani]:
    """
    En yakın toplanma alanları. Yürüme ağı yüklüyse kuş uçuşu en yakın YURUME_ADAY alan yürüme mesafesine göre
    sıralanır (yolu bulunamayanlar sona, kendi aralarında kuş uçuşuna göre). Ağ yoksa kuş uçuşu sırası.
    Neden: 39 mahallenin 7'sinde kuş uçuşu en yakın alan yürüyerek en yakın değil (D-100, Marmaray hattı gibi
    engeller); bu mahallelerde fark ortalama 131 m, en çok 422 m (rota_olcumu.md).
    """
    sirali = sorted(((mesafe_m(ref, a.konum), a) for a in DB.toplanma if a.konum), key=lambda x: x[0])
    if sinir_m is not None:
        sirali = [(d, a) for d, a in sirali if d <= sinir_m]
    adaylar = sirali[: max(limit, YURUME_ADAY)]
    yuru = yuruyus.toplanma_mesafeleri(ref, [a for _, a in adaylar])
    sonuc = [
        a.model_copy(
            update={
                "mesafeM": round(d),
                "yuruyusM": yuru.get(a.id),
                "yuruyusDk": None if yuru.get(a.id) is None else yuruyus.sure_dk(yuru[a.id]),
            }
        )
        for d, a in adaylar
    ]
    if yuru:
        sonuc.sort(key=lambda a: (a.yuruyusM is None, a.yuruyusM or 0, a.mesafeM))
    return sonuc[:limit]


def _halkada(nokta: Coordinate, halka: list[Coordinate]) -> bool:
    """Işın atma (ray casting): nokta halkanın içinde mi? Küçük alanda enlem/boylam düzlem sayılabilir."""
    x, y, icinde = nokta.longitude, nokta.latitude, False
    j = len(halka) - 1
    for i in range(len(halka)):
        xi, yi, xj, yj = halka[i].longitude, halka[i].latitude, halka[j].longitude, halka[j].latitude
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            icinde = not icinde
        j = i
    return icinde


def pilot_icinde(nokta: Coordinate) -> bool:
    """Nokta bir pilot mahalle poligonunun içinde mi (delikler hariç)?"""
    for liste in DB.sinirlar.values():
        for s in liste:
            if _halkada(nokta, s.halkalar[0]) and not any(_halkada(nokta, d) for d in s.halkalar[1:]):
                return True
    return False


@app.post("/toplanma-alanlari/yakin", response_model=list[ToplanmaAlani], tags=["toplanma"])
def yakindaki_toplanma_alanlari(istek: YakinAlanIstek):
    """
    Kullanıcının o anki konumuna kuş uçuşu en yakın toplanma alanları (seçili mahalleden bağımsız).
    POST: konum kişisel veridir; URL'ye / erişim kaydına girmesin. Konum loglanmaz, saklanmaz.
    Kullanıcı pilot ilçelerin (Kadıköy, Maltepe) dışındaysa [] döner: orada kendi ilçesinin alanları
    listemizde yok, pilot alanlardan birini "en yakın" diye göstermek yanıltıcı olur
    (ör. Sancaktepe'den 4,9 km'deki Maltepe parkı). 5 km sınırı ek güvence.
    """
    ref = Coordinate(latitude=istek.latitude, longitude=istek.longitude)
    if not pilot_icinde(ref):
        return []
    return _en_yakin(ref, istek.limit, YAKIN_SINIR_M)


@app.post(
    "/rota/yuru",
    response_model=RotaSonucu,
    tags=["toplanma"],
    responses={
        404: {"description": "Yaya yolu bulunamadı ya da alan yok"},
        422: {"description": "Konum pilot dışında / yaya ağına uzak"},
        503: {"description": "Yürüme ağı yüklü değil"},
    },
)
def yuru_rotasi(istek: RotaIstek):
    """
    Kullanıcı konumundan bir toplanma alanına yaya yolu (OSM) ve mesafe/süre.
    POST: konum URL'ye / erişim kaydına girmesin. Konum loglanmaz, saklanmaz.
    Yalnızca pilot ilçelerde (Kadıköy, Maltepe) çalışır; dışında 422 döner.
    """
    alan = next((a for a in DB.toplanma if a.id == istek.alanId), None)
    if alan is None or alan.konum is None:
        raise HTTPException(404, detail=f"Toplanma alanı bulunamadı ya da koordinatı yok: {istek.alanId}")
    ref = Coordinate(latitude=istek.latitude, longitude=istek.longitude)
    if not pilot_icinde(ref):
        raise HTTPException(422, detail="Konum pilot ilçelerin (Kadıköy, Maltepe) dışında; rota gösterilemiyor.")
    try:
        return yuruyus.rota(ref, alan)
    except yuruyus.RotaHatasi as e:
        raise HTTPException(e.status, detail=e.mesaj) from None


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


@app.post("/asistan/sor", response_model=AsistanCevap, tags=["asistan"])
def asistan_sor(istek: AsistanIstek):
    try:
        return asistan.sor(istek)
    except kaynaklar.KaynakHatasi as e:
        raise HTTPException(e.status, detail=e.mesaj) from None
    except asistan.gemini.ServisHatasi as e:
        raise HTTPException(e.status, detail="Asistan şu anda yanıt veremiyor. Lütfen tekrar deneyin.") from None


@app.post("/plan", response_model=PlanSonucu, tags=["plan"])
def kisisel_plan_uret(istek: PlanIstek):
    """Onaylanan profili ve mahalle riskini yalnız sunucuda eşleştirir."""
    if not istek.onaylandi:
        raise HTTPException(422, detail="Önce hane profilinizi onaylayın.")
    m = next((m for m in DB.mahalleler.values() if m.uavtKodu == istek.uavtKodu), None)
    if not m:
        raise HTTPException(404, detail="Mahalle bulunamadı.")
    try:
        return kisisel_plan.olustur(istek.profil, DB.riskler.get(m.id))
    except (OSError, ValueError, KeyError):
        raise HTTPException(503, detail="AFAD kaynakları doğrulanamadı.") from None
