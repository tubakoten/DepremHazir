"""
Yürüme rotası testleri (#21). OSM'e gitmez: küçük, elle kurulmuş bir yaya ağı kullanır.
Çalıştırma (backend/ klasöründe): python -m pytest -q tests/test_rota.py
"""

import networkx as nx
import pytest
from fastapi.testclient import TestClient

import yuruyus
import main
from main import app, pilot_icinde
from modeller import Coordinate, ToplanmaAlani

# Kadıköy içinde küçük bir ağ: 4 düğüm, kare; bir de kopuk düğüm (yol yok testi için).
BASLANGIC = (40.9900, 29.0300)  # Kadıköy merkez civarı (pilot içinde)


def _ag():
    G = nx.MultiDiGraph()
    lat0, lon0 = BASLANGIC
    d = 0.001  # ~111 m
    noktalar = {1: (lat0, lon0), 2: (lat0, lon0 + d), 3: (lat0 + d, lon0 + d), 4: (lat0 + d, lon0)}
    for n, (la, lo) in noktalar.items():
        G.add_node(n, x=lo, y=la)
    for u, v in [(1, 2), (2, 3), (3, 4), (4, 1)]:
        for a, b in [(u, v), (v, u)]:
            G.add_edge(a, b, length=111.0)
    # Kopuk düğüm: hiçbir kenarla bağlı değil, Kadıköy içinde
    G.add_node(99, x=lon0 + 0.002, y=lat0 + 0.002)
    return G


@pytest.fixture
def ag_ayarli():
    yuruyus._ayarla(_ag())
    yield
    yuruyus._AG = None


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _alan(konum):
    return ToplanmaAlani(
        id="test-alan", ad="Test", adres=None, ilceId="kadikoy", mahalleId="x", mahalleAd="Test",
        alanM2=None, alanM2Kaynagi=None, konum=konum, konumKaynagi="osm",
        mesafeM=None, kaynak="test",
    )


def test_pilot_icinde_test_noktasi(client):  # client: lifespan ile veri yüklenir
    assert pilot_icinde(Coordinate(latitude=BASLANGIC[0], longitude=BASLANGIC[1]))


def test_rota_mesafe_ve_cizgi(ag_ayarli):
    # 1 → 3 en kısa yol: 2 ya da 4 üzerinden, iki kenar = 222 m
    alan = _alan(Coordinate(latitude=BASLANGIC[0] + 0.001, longitude=BASLANGIC[1] + 0.001))
    s = yuruyus.rota(Coordinate(latitude=BASLANGIC[0], longitude=BASLANGIC[1]), alan)
    assert s.yuruyusM == 222
    assert s.sureDk == 3  # 222 m / 75 m/dk → 2,96 → 3
    assert s.kullaniciDugumM == 0
    assert s.cizgi[0].latitude == BASLANGIC[0]  # kullanıcı noktasıyla başlar
    assert s.cizgi[-1] == alan.konum  # alanla biter
    assert s.kaynak.startswith("OpenStreetMap")


def test_rota_ayni_dugum(ag_ayarli):
    alan = _alan(Coordinate(latitude=BASLANGIC[0], longitude=BASLANGIC[1]))
    s = yuruyus.rota(Coordinate(latitude=BASLANGIC[0], longitude=BASLANGIC[1]), alan)
    assert s.yuruyusM == 0 and s.sureDk == 0


def test_rota_yol_yok(ag_ayarli):
    # Kopuk düğüme (99) en yakın nokta; ağda yolu yok
    konum = Coordinate(latitude=BASLANGIC[0] + 0.002, longitude=BASLANGIC[1] + 0.002)
    with pytest.raises(yuruyus.RotaHatasi) as e:
        yuruyus.rota(Coordinate(latitude=BASLANGIC[0], longitude=BASLANGIC[1]), _alan(konum))
    assert e.value.status == 404


def test_rota_ag_uzak(ag_ayarli):
    uzak = Coordinate(latitude=BASLANGIC[0] + 0.01, longitude=BASLANGIC[1])  # ~1,1 km
    with pytest.raises(yuruyus.RotaHatasi) as e:
        yuruyus.rota(uzak, _alan(Coordinate(latitude=BASLANGIC[0], longitude=BASLANGIC[1])))
    assert e.value.status == 422


def test_rota_ag_yok_503():
    yuruyus._AG = None
    with pytest.raises(yuruyus.RotaHatasi) as e:
        yuruyus.rota(Coordinate(latitude=0, longitude=0), _alan(Coordinate(latitude=0, longitude=0)))
    assert e.value.status == 503


def test_endpoint_gecerli_istek(client, ag_ayarli, monkeypatch):
    alan = _alan(Coordinate(latitude=BASLANGIC[0] + 0.001, longitude=BASLANGIC[1] + 0.001))
    monkeypatch.setattr(main.DB, "toplanma", [alan])
    r = client.post("/rota/yuru", json={"latitude": BASLANGIC[0], "longitude": BASLANGIC[1], "alanId": "test-alan"})
    assert r.status_code == 200
    j = r.json()
    assert j["yuruyusM"] == 222 and j["sureDk"] == 3 and j["alanId"] == "test-alan"
    assert len(j["cizgi"]) >= 3


def test_endpoint_bilinmeyen_alan(client, ag_ayarli, monkeypatch):
    monkeypatch.setattr(main.DB, "toplanma", [])
    r = client.post("/rota/yuru", json={"latitude": BASLANGIC[0], "longitude": BASLANGIC[1], "alanId": "yok-999"})
    assert r.status_code == 404


def test_endpoint_pilot_disi(client, ag_ayarli, monkeypatch):
    alan = _alan(Coordinate(latitude=BASLANGIC[0], longitude=BASLANGIC[1]))
    monkeypatch.setattr(main.DB, "toplanma", [alan])
    # Sancaktepe: pilot dışı
    r = client.post("/rota/yuru", json={"latitude": 41.0020, "longitude": 29.2310, "alanId": "test-alan"})
    assert r.status_code == 422


def test_endpoint_gecersiz_girdi(client):
    assert client.post("/rota/yuru", json={"latitude": 95, "longitude": 29, "alanId": "mal-002"}).status_code == 422
    assert client.post("/rota/yuru", json={"latitude": 40, "longitude": 29}).status_code == 422
    assert client.get("/rota/yuru").status_code == 405


def test_endpoint_ag_yok_503(client, monkeypatch):
    alan = _alan(Coordinate(latitude=BASLANGIC[0], longitude=BASLANGIC[1]))
    monkeypatch.setattr(main.DB, "toplanma", [alan])
    yuruyus._AG = None
    r = client.post("/rota/yuru", json={"latitude": BASLANGIC[0], "longitude": BASLANGIC[1], "alanId": "test-alan"})
    assert r.status_code == 503


# --- Liste: yürüme mesafesi ve sıralama (rota_olcumu.md) ---


def test_toplanma_mesafeleri_kapidan_kapiya(ag_ayarli):
    ref = Coordinate(latitude=BASLANGIC[0], longitude=BASLANGIC[1])
    karsi = _alan(Coordinate(latitude=BASLANGIC[0] + 0.001, longitude=BASLANGIC[1] + 0.001))  # düğüm 3
    kopuk = _alan(Coordinate(latitude=BASLANGIC[0] + 0.002, longitude=BASLANGIC[1] + 0.002)).model_copy(
        update={"id": "kopuk"}
    )  # düğüm 99, yol yok
    m = yuruyus.toplanma_mesafeleri(ref, [karsi, kopuk])
    assert m == {"test-alan": 222, "kopuk": None}
    # Tek rota ile liste aynı mesafeyi verir (kart ile rota çelişmesin)
    assert yuruyus.rota(ref, karsi).yuruyusM == m["test-alan"]


def test_toplanma_mesafeleri_ag_yoksa_bos():
    yuruyus._AG = None
    assert yuruyus.toplanma_mesafeleri(Coordinate(latitude=0, longitude=0), []) == {}


def test_liste_yurume_mesafesine_gore_siralanir(monkeypatch):
    # 1–4 arasındaki kenar yok (ör. demiryolu): 4'e kuş uçuşu 111 m ama yürüme 1→2→3→4 = 333 m.
    G = _ag()
    G.remove_edge(1, 4)
    G.remove_edge(4, 1)
    yuruyus._ayarla(G)
    try:
        lat0, lon0 = BASLANGIC
        yakin_kus = _alan(Coordinate(latitude=lat0 + 0.001, longitude=lon0)).model_copy(update={"id": "dugum4"})
        yakin_yuru = _alan(Coordinate(latitude=lat0 + 0.001, longitude=lon0 + 0.001)).model_copy(
            update={"id": "dugum3"}
        )
        monkeypatch.setattr(main.DB, "toplanma", [yakin_kus, yakin_yuru])
        sonuc = main._en_yakin(Coordinate(latitude=lat0, longitude=lon0), 2)
        assert [a.id for a in sonuc] == ["dugum3", "dugum4"]  # kuş uçuşu sırası tersine döndü
        assert [a.yuruyusM for a in sonuc] == [222, 333]
        assert sonuc[0].mesafeM > sonuc[1].mesafeM
        assert sonuc[0].yuruyusDk == 3
        # Ağ yoksa kuş uçuşu sırası, yürüme alanları null
        yuruyus._AG = None
        sonuc = main._en_yakin(Coordinate(latitude=lat0, longitude=lon0), 2)
        assert [a.id for a in sonuc] == ["dugum4", "dugum3"] and sonuc[0].yuruyusM is None
    finally:
        yuruyus._AG = None
