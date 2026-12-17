"""
Çalıştırma (backend/ klasöründe):  python -m pytest -q
"""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


from main import app  # noqa: E402

TYPES_TS = Path(__file__).resolve().parents[2] / "mobile" / "src" / "data" / "types.ts"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # "with" → lifespan çalışır, veri yüklenir
        yield c


def test_saglik_sayilari(client):
    r = client.get("/").json()
    # VERI_KONTROL_RAPORU.md: TÜİK 961 kayıt, 950 tam UAVT eşleşmesi
    assert r == {"durum": "ok", "ilceSayisi": 39, "mahalleSayisi": 961, "riskVerisiOlanMahalle": 950}


def test_ilceler(client):
    ilceler = client.get("/ilceler").json()
    assert len(ilceler) == 39
    kadikoy = next(i for i in ilceler if i["id"] == "kadikoy")
    assert kadikoy["ad"] == "Kadıköy" and kadikoy["pilot"] is True
    assert {i["id"] for i in ilceler if i["pilot"]} == {"kadikoy", "maltepe"}
    assert any(i["id"] == "eyupsultan" for i in ilceler)  # İBB'de "EYÜP" yazıyor


def test_pilot_mahalleler(client):
    kadikoy = client.get("/ilceler/kadikoy/mahalleler").json()
    maltepe = client.get("/ilceler/maltepe/mahalleler").json()
    assert len(kadikoy) == 21 and len(maltepe) == 18
    acibadem = next(m for m in kadikoy if m["id"] == "kadikoy-acibadem")
    assert acibadem["uavtKodu"] == "40509" and acibadem["merkez"] is not None
    # Pilot ilçelerde her mahallenin merkezi var (OSM poligonundan)
    assert all(m["merkez"] for m in kadikoy + maltepe)
    # Pilot dışı mahallelerde koordinat uydurulmaz
    adalar = client.get("/ilceler/adalar/mahalleler").json()
    assert all(m["merkez"] is None for m in adalar)


def _icinde(nokta, halka):
    """Işın atma ile nokta-poligon testi (enlem/boylam)."""
    x, y = nokta["longitude"], nokta["latitude"]
    ic = False
    for a, b in zip(halka, halka[1:]):
        if (a["latitude"] > y) != (b["latitude"] > y):
            xk = a["longitude"] + (y - a["latitude"]) * (b["longitude"] - a["longitude"]) / (b["latitude"] - a["latitude"])
            if x < xk:
                ic = not ic
    return ic


def test_mahalle_sinirlari(client):
    kadikoy = client.get("/ilceler/kadikoy/mahalle-sinirlari").json()
    maltepe = client.get("/ilceler/maltepe/mahalle-sinirlari").json()
    assert len(kadikoy) == 21 and len(maltepe) == 18
    assert all(s["riskSinifi"] in (1, 2, 3, 4, 5) for s in kadikoy + maltepe)
    merkezler = {m["id"]: m["merkez"] for i in ("kadikoy", "maltepe") for m in client.get(f"/ilceler/{i}/mahalleler").json()}
    # Her mahallenin merkezi kendi poligonunun içinde
    assert all(_icinde(merkezler[s["mahalleId"]], s["halkalar"][0]) for s in kadikoy + maltepe)
    assert client.get("/ilceler/adalar/mahalle-sinirlari").json() == []
    assert client.get("/ilceler/yok/mahalle-sinirlari").status_code == 404


def test_kadikoy_acibadem_gercek_ibb_sayilari(client):
    r = client.get("/mahalleler/kadikoy-acibadem/risk").json()
    # data/raw/deprem_senaryosu_ibb.csv: KADIKÖY;ACIBADEM;40509;9;20;113;367;12;6;38;73;1;0;1;953
    assert r["gostergeler"] == {
        "cokAgirHasarliBina": 9,
        "agirHasarliBina": 20,
        "ortaHasarliBina": 113,
        "hafifHasarliBina": 367,
        "canKaybi": 12,
        "agirYarali": 6,
        "hastanedeTedavi": 38,
        "hafifYarali": 73,
        "dogalgazBoruHasari": 1,
        "icmeSuyuBoruHasari": 0,
        "atikSuBoruHasari": 1,
        "geciciBarinma": 953,
    }
    assert r["nufus"] == 28143  # TÜİK 2025
    # data/scripts/risk_score.py --ornek Kadıköy Acıbadem → 49.96, sınıf 3 (belgeler/risk_yontemi.md'deki elle hesap)
    assert r["riskPuani"] == 49.96 and r["riskSinifi"] == 3
    assert r["demo"] is False and "gece" in r["uyari"]
    assert any("risk yöntemi" in k["ad"] for k in r["kaynaklar"])


def test_risk_siniflari_beste_bir(client):
    import veri

    siniflar = [r.riskSinifi for r in veri.yukle().riskler.values()]
    assert len(siniflar) == 950 and None not in siniflar
    assert {s: siniflar.count(s) for s in range(1, 6)} == {1: 190, 2: 190, 3: 190, 4: 190, 5: 190}


def test_dusuk_nufus_uyarisi(client):
    # Fatih / Tahtakale: 13 kişi → oranlar küçük sayılara dayanıyor
    r = client.get("/mahalleler/fatih-tahtakale/risk").json()
    assert "az kişi yaşadığı" in r["uyari"]


def test_ad_farki_olan_kayit(client):
    # UAVT 40358: İBB "EYÜP / AKŞEMSETTİN", TÜİK "Eyüpsultan / Akşemsettin" → UAVT ile bağlanır
    r = client.get("/mahalleler/eyupsultan-aksemsettin/risk").json()
    assert r["ibbKaydi"] == {"ilce": "EYÜP", "mahalle": "AKŞEMSETTİN", "uavtKodu": "40358"}


@pytest.mark.parametrize(
    "mahalle_id",
    [
        "umraniye-finanskent",  # TÜİK'e yeni girmiş, İBB'de yok
        "sile-teke",  # UAVT farklı, sadece adla eşleşiyor → rapora göre bağlanmaz
    ],
)
def test_eslesmeyen_mahallede_risk_404(client, mahalle_id):
    assert client.get(f"/mahalleler/{mahalle_id}").status_code == 200
    r = client.get(f"/mahalleler/{mahalle_id}/risk")
    assert r.status_code == 404 and "eşleşmedi" in r.json()["detail"]


def test_bilinmeyen_idler_404(client):
    assert client.get("/ilceler/yok/mahalleler").status_code == 404
    assert client.get("/mahalleler/yok/risk").status_code == 404


# --- types.ts ile birebir uyum ---


def _ts_alanlari(tip: str) -> set[str]:
    """types.ts'teki `export type X = { ... }` bloğunun üst seviye alan adları."""
    kaynak = TYPES_TS.read_text(encoding="utf-8")
    govde = re.search(rf"export type {tip} = \{{\n(.*?)\n\}};", kaynak, re.S).group(1)
    return set(re.findall(r"^  (\w+)\??:", govde, re.M))


def _ts_gostergeler() -> set[str]:
    kaynak = TYPES_TS.read_text(encoding="utf-8")
    govde = re.search(r"gostergeler: \{\n(.*?)\n  \};", kaynak, re.S).group(1)
    return set(re.findall(r"^    (\w+):", govde, re.M))


def test_alan_adlari_types_ts_ile_ayni(client):
    ilce = client.get("/ilceler").json()[0]
    mahalle = client.get("/ilceler/kadikoy/mahalleler").json()[0]
    risk = client.get("/mahalleler/kadikoy-acibadem/risk").json()
    assert set(ilce) == _ts_alanlari("Ilce")
    assert set(mahalle) == _ts_alanlari("Mahalle")
    assert set(risk) == _ts_alanlari("MahalleRisk")
    assert set(risk["gostergeler"]) == _ts_gostergeler()
    sinir = client.get("/ilceler/kadikoy/mahalle-sinirlari").json()[0]
    assert set(sinir) == _ts_alanlari("MahalleSiniri")
    alan = client.get("/mahalleler/kadikoy-acibadem/toplanma-alanlari").json()[0]
    assert set(alan) == _ts_alanlari("ToplanmaAlani")


# --- Toplanma alanları (#8) ---


def _sirali(alanlar) -> bool:
    """Yürüme ağı yüklüyse yürüme mesafesine (yolu olmayanlar sonda), değilse kuş uçuşuna göre artan sıra."""
    if any(a["yuruyusM"] is not None for a in alanlar):
        anahtar = [(a["yuruyusM"] is None, a["yuruyusM"] or 0) for a in alanlar]
    else:
        anahtar = [a["mesafeM"] for a in alanlar]
    return anahtar == sorted(anahtar)


def test_toplanma_her_pilot_mahallede_en_az_bir(client):
    for ilce in ("kadikoy", "maltepe"):
        for m in client.get(f"/ilceler/{ilce}/mahalleler").json():
            alanlar = client.get(f"/mahalleler/{m['id']}/toplanma-alanlari").json()
            assert 1 <= len(alanlar) <= 3, m["id"]
            assert _sirali(alanlar), m["id"]  # en yakından uzağa
            assert all(a["konum"] and a["konumKaynagi"] in ("belediye", "osm", "elle") for a in alanlar)
            assert all(not a["demo"] for a in alanlar)


def test_toplanma_lat_lon_siralamayi_degistirir(client):
    url = "/mahalleler/kadikoy-acibadem/toplanma-alanlari"
    merkeze_gore = [a["id"] for a in client.get(url).json()]
    # Maltepe sahili: Acıbadem'deki alanlar artık en yakın olmamalı
    konuma_gore = client.get(url, params={"lat": 40.92, "lon": 29.15}).json()
    assert [a["id"] for a in konuma_gore] != merkeze_gore
    assert all(a["ilceId"] == "maltepe" for a in konuma_gore)
    assert client.get(url, params={"lat": 40.92}).status_code == 422  # tek başına lat yetmez
    assert len(client.get(url, params={"limit": 10}).json()) == 10


def test_toplanma_yakin_kullanici_konumu(client):
    url = "/toplanma-alanlari/yakin"
    # Maltepe'de bir mahalle merkezi (poligonun içinde) → Maltepe alanları, en yakından uzağa, 5 km içinde
    merkez = client.get("/ilceler/maltepe/mahalleler").json()[0]["merkez"]
    alanlar = client.post(url, json=merkez).json()
    assert len(alanlar) == 3 and all(a["ilceId"] == "maltepe" for a in alanlar)
    assert _sirali(alanlar) and all(a["mesafeM"] <= 5000 for a in alanlar)
    assert set(alanlar[0]) == _ts_alanlari("ToplanmaAlani")
    # Mahalle merkezine göre GET ile aynı sıralama (aynı nokta → aynı sonuç)
    m = client.get("/mahalleler/kadikoy-acibadem").json()["merkez"]
    get_ids = [a["id"] for a in client.get("/mahalleler/kadikoy-acibadem/toplanma-alanlari").json()]
    post_ids = [a["id"] for a in client.post(url, json={**m, "limit": 3}).json()]
    assert post_ids == get_ids
    assert len(client.post(url, json={**m, "limit": 10}).json()) == 10


def test_toplanma_yakin_pilot_disi_ve_gecersiz(client):
    url = "/toplanma-alanlari/yakin"
    assert client.post(url, json={"latitude": 41.0430, "longitude": 28.9860}).json() == []  # Beyoğlu, >5 km
    # Sancaktepe: Maltepe'deki bir alan 5 km içinde olsa da pilot dışı → [] (yanıltıcı "en yakın" yok)
    assert client.post(url, json={"latitude": 41.0020, "longitude": 29.2310}).json() == []
    assert client.post(url, json={"latitude": 37.33, "longitude": -122.03}).json() == []  # simülatör varsayılanı
    assert client.post(url, json={"latitude": 95, "longitude": 29}).status_code == 422
    assert client.post(url, json={"latitude": 40.92}).status_code == 422
    assert client.post(url, json={"latitude": 40.92, "longitude": 29.15, "limit": 0}).status_code == 422
    # Konum URL'ye girmez: GET yok
    assert client.get(url, params={"latitude": 40.92, "longitude": 29.15}).status_code == 405


def test_pilot_icinde_her_mahalle_merkezi(client):
    import main
    from modeller import Coordinate

    for ilce in ("kadikoy", "maltepe"):
        for m in client.get(f"/ilceler/{ilce}/mahalleler").json():
            assert main.pilot_icinde(Coordinate(**m["merkez"])), m["id"]
    assert not main.pilot_icinde(Coordinate(latitude=41.0020, longitude=29.2310))  # Sancaktepe
    assert not main.pilot_icinde(Coordinate(latitude=40.9900, longitude=29.1200))  # Ataşehir


def test_toplanma_pilot_disi_bos_ve_bilinmeyen_404(client):
    assert client.get("/mahalleler/adalar-maden/toplanma-alanlari").json() == []
    assert client.get("/mahalleler/yok/toplanma-alanlari").status_code == 404


def test_toplanma_gercek_kayit_ve_tahmin_yok(client):
    import veri

    alanlar = {a.id: a for a in veri.yukle().toplanma}
    # Belediye koordinatı (data/raw/toplanma_alanlari.xlsx, Maltepe, 2019) — değiştirilmeden gelir
    b = alanlar["mal-003"]
    assert (b.ad, b.konum.latitude, b.konum.longitude, b.alanM2) == ("Büyükşehir Parkı", 40.93939, 29.13163, 18940)
    assert b.konumKaynagi == "belediye" and b.alanM2Kaynagi == "belediye"
    # Kadıköy listesinde m² yok: OSM'de bulunamayanlar null kalır, uydurulmaz
    assert all(a.alanM2Kaynagi == "osm" for a in alanlar.values() if a.ilceId == "kadikoy" and a.alanM2)
    # Tekrar işaretli kayıtlar listede yok
    assert len(alanlar) == len(set(alanlar))


def test_okunur_ad():
    from veri import okunur_ad

    assert okunur_ad("ÇAMLIK PARKI", "Çamlık Parkı", "1.0") == "Çamlık Parkı"
    assert okunur_ad("İHSAN SUNGU İLKOKULU BAHÇESİ", "", "") == "İhsan Sungu İlkokulu Bahçesi"
    assert okunur_ad("TANSOKAKPARKI", "Tan Sokak Parkı", "1.0") == "Tan Sokak Parkı"
    # OSM adı yalnızca birebir eşleşmede kullanılır; belediyenin adı başka bir adla değiştirilmez
    assert okunur_ad("ORHANGAZİANADOLUİ.H.L.", "Orhangazi Anadolu İmam Hatip Lisesi", "0.914") == "ORHANGAZİANADOLUİ.H.L."
    assert okunur_ad("İBB BARBAROS HAYRETTİN PAŞA ORTAOKULU", "", "") == "İBB Barbaros Hayrettin Paşa Ortaokulu"
    assert okunur_ad("Derviş Sokak Parkı", "", "") == "Derviş Sokak Parkı"
    assert okunur_ad("J.ER CEMAL TÜFEKCİOĞLU PARKI", "", "") == "J.Er Cemal Tüfekcioğlu Parkı"
    assert okunur_ad("E.C.A ELGİNKAN ANADOLU LİSESİ", "", "") == "E.C.A Elginkan Anadolu Lisesi"
