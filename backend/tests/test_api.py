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
    # Pilot dışı mahallelerde koordinat uydurulmaz
    adalar = client.get("/ilceler/adalar/mahalleler").json()
    assert all(m["merkez"] is None for m in adalar)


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
