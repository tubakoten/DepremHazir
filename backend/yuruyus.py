"""
Yürüme rotası (#21). OSM yaya ağı üzerinde en kısa yol (networkx Dijkstra).

Ağ dosyası data/processed/yuruyus_agi.graphml, data/scripts/yuruyus_agi.py ile üretilir (Overpass'e internet gerekir,
repoya eklenmez). Dosya yoksa uygulama yine açılır; /rota/yuru 503 döner.

Konum ve hedef, yaya ağındaki en yakın düğüme "yapıştırılır". Yürüme mesafesi "kapıdan kapıya" sayılır:
başlangıç → en yakın düğüm (kuş uçuşu) + ağ üzerindeki yol + hedef düğüm → alan (kuş uçuşu).
Liste sıralaması (toplanma_mesafeleri) ve tek rota (rota) aynı tanımı kullanır; ölçüm: data/processed/rota_olcumu.md.
Konum loglanmaz, saklanmaz.
"""

import logging
import math
import time
from pathlib import Path

import networkx as nx
import numpy as np
from shapely import wkt

from modeller import Coordinate, RotaSonucu, ToplanmaAlani

log = logging.getLogger("uvicorn.error")

AG_YOLU = Path(__file__).resolve().parent.parent / "data" / "processed" / "yuruyus_agi.graphml"
YURUME_M_DK = 75  # ~4,5 km/sa, ortalama yetişkin yürüyüşü
EN_FAZLA_BAGLANTI_M = 500  # konum / hedef yaya ağından bu kadar uzaksa rota yok
KESIM_M = 8000  # liste için Dijkstra bu ağ mesafesinde durur (pilot ilçelerde en uzak "en yakın alan" ~3,1 km)
KAYNAK = "OpenStreetMap (ODbL)"
_R = 6_371_000


class RotaHatasi(Exception):
    def __init__(self, status: int, mesaj: str):
        super().__init__(mesaj)
        self.status = status
        self.mesaj = mesaj


class _Ag:
    def __init__(self, G: nx.MultiDiGraph | nx.DiGraph):
        self.G = G
        self.ids = list(G.nodes)
        self.lat = np.array([float(G.nodes[n]["y"]) for n in self.ids])
        self.lon = np.array([float(G.nodes[n]["x"]) for n in self.ids])


_AG: _Ag | None = None
_ALAN_DUGUM: dict[str, tuple[int, float]] = {}  # alan id → (en yakın düğüm, uzaklık m); ağ yüklenince dolar


def yukle(yol: Path = AG_YOLU) -> bool:
    """GraphML'i belleğe alır. Dosya yoksa False döner ve uyarı yazar."""
    global _AG
    if not yol.exists():
        log.warning("Yürüme ağı yok (%s). `python data/scripts/yuruyus_agi.py` çalıştırın; /rota/yuru 503 döner.", yol)
        return False
    t = time.time()
    G = nx.read_graphml(yol, node_type=int)
    # GraphML'de değerler metin olarak gelir; sayıya çevir.
    for _, d in G.nodes(data=True):
        d["x"], d["y"] = float(d["x"]), float(d["y"])
    for u, v, d in _kenarlar(G):
        d["length"] = float(d.get("length", 0.0))
    _AG = _Ag(G)
    _ALAN_DUGUM.clear()
    log.info("Yürüme ağı: %d düğüm, %d kenar (%.1f sn).", G.number_of_nodes(), G.number_of_edges(), time.time() - t)
    return True


def _ayarla(G) -> None:
    """Testler için: hazır bir ağı yükler."""
    global _AG
    _AG = _Ag(G)
    _ALAN_DUGUM.clear()


def hazir() -> bool:
    return _AG is not None


def _kenarlar(G):
    """Çok kenarlı ve tek kenarlı grafları aynı biçimde gezer."""
    for u, v, d in G.edges(data=True):
        yield u, v, d


def _kenar_listesi(G, u, v) -> list[dict]:
    veri = G[u][v]
    return list(veri.values()) if G.is_multigraph() else [veri]


def _en_kisa_kenar(G, u, v) -> dict:
    return min(_kenar_listesi(G, u, v), key=lambda e: e.get("length", math.inf))


def _mesafe(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    f1, f2 = math.radians(lat1), math.radians(lat2)
    df, dl = f2 - f1, math.radians(lon2 - lon1)
    h = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 2 * _R * math.asin(math.sqrt(h))


def _en_yakin_dugum(ag: _Ag, lat: float, lon: float) -> tuple[int, float]:
    f1 = np.radians(lat)
    f2 = np.radians(ag.lat)
    df = f2 - f1
    dl = np.radians(ag.lon - lon)
    h = np.sin(df / 2) ** 2 + np.cos(f1) * np.cos(f2) * np.sin(dl / 2) ** 2
    d = 2 * _R * np.arcsin(np.sqrt(h))
    i = int(np.argmin(d))
    return ag.ids[i], float(d[i])


def _kenar_koordinatlari(G, u, v) -> list[tuple[float, float]]:
    """u→v kenarının (lat, lon) noktaları, u'dan v'ye doğru sıralı."""
    d = _en_kisa_kenar(G, u, v)
    geom = d.get("geometry")
    if geom is None:
        return [(G.nodes[u]["y"], G.nodes[u]["x"]), (G.nodes[v]["y"], G.nodes[v]["x"])]
    if isinstance(geom, str):
        geom = wkt.loads(geom)
    pts = [(y, x) for x, y in geom.coords]
    su = (G.nodes[u]["y"], G.nodes[u]["x"])
    if (pts[0][0] - su[0]) ** 2 + (pts[0][1] - su[1]) ** 2 > (pts[-1][0] - su[0]) ** 2 + (pts[-1][1] - su[1]) ** 2:
        pts.reverse()
    return pts


def _alan_dugumu(alan: ToplanmaAlani) -> tuple[int, float]:
    if alan.id not in _ALAN_DUGUM:
        _ALAN_DUGUM[alan.id] = _en_yakin_dugum(_AG, alan.konum.latitude, alan.konum.longitude)
    return _ALAN_DUGUM[alan.id]


def toplanma_mesafeleri(ref: Coordinate, alanlar: list[ToplanmaAlani]) -> dict[str, int | None]:
    """
    Bir noktadan birden çok alana kapıdan kapıya yürüme mesafesi (m), tek Dijkstra ile.
    Ağ yüklü değilse {} döner; yol yoksa / nokta ağa çok uzaksa o alan için None.
    """
    if _AG is None:
        return {}
    s, ds = _en_yakin_dugum(_AG, ref.latitude, ref.longitude)
    if ds > EN_FAZLA_BAGLANTI_M:
        return {a.id: None for a in alanlar}
    uzaklik = nx.single_source_dijkstra_path_length(_AG.G, s, cutoff=KESIM_M, weight="length")
    sonuc: dict[str, int | None] = {}
    for a in alanlar:
        if a.konum is None:
            sonuc[a.id] = None
            continue
        t, dt = _alan_dugumu(a)
        sonuc[a.id] = None if dt > EN_FAZLA_BAGLANTI_M or t not in uzaklik else round(ds + uzaklik[t] + dt)
    return sonuc


def sure_dk(m: int) -> int:
    return math.ceil(m / YURUME_M_DK) if m else 0


def rota(ref: Coordinate, alan: ToplanmaAlani) -> RotaSonucu:
    if _AG is None or alan.konum is None:
        raise RotaHatasi(503, "Yürüme ağı yüklü değil.")
    G = _AG.G
    s, ds = _en_yakin_dugum(_AG, ref.latitude, ref.longitude)
    t, dt = _alan_dugumu(alan)
    if ds > EN_FAZLA_BAGLANTI_M:
        raise RotaHatasi(422, "Konumunuz yaya yolu ağına çok uzak; yürüme rotası hesaplanamıyor.")
    if dt > EN_FAZLA_BAGLANTI_M:
        raise RotaHatasi(422, "Bu toplanma alanına yaya yolu ağından ulaşılamıyor.")
    try:
        yol = nx.shortest_path(G, s, t, weight="length") if s != t else [s]
    except nx.NetworkXNoPath:
        raise RotaHatasi(404, "Bu iki nokta arasında yaya yolu bulunamadı.") from None

    noktalar: list[tuple[float, float]] = [(G.nodes[yol[0]]["y"], G.nodes[yol[0]]["x"])]
    toplam = 0.0
    for u, v in zip(yol, yol[1:]):
        toplam += float(_en_kisa_kenar(G, u, v).get("length", 0.0))
        noktalar.extend(_kenar_koordinatlari(G, u, v)[1:])

    cizgi = [ref, *[Coordinate(latitude=la, longitude=lo) for la, lo in noktalar], alan.konum]
    m = round(ds + toplam + dt)  # kapıdan kapıya: listedeki yuruyusM ile aynı tanım
    return RotaSonucu(
        alanId=alan.id,
        yuruyusM=m,
        sureDk=sure_dk(m),
        cizgi=cizgi,
        kullaniciDugumM=round(ds),
        kaynak=KAYNAK,
    )
