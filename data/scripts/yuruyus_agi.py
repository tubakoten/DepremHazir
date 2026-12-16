"""
Yürüme ağı (#21): pilot ilçeler (Kadıköy, Maltepe) + tampon için OSM yaya ağını indirir ve
data/processed/yuruyus_agi.graphml olarak kaydeder. Backend (backend/yuruyus.py) bunu açılışta yükler.

Yalnızca internetli bilgisayarda çalışır (Overpass API). Sonuç bir kez üretilir; kullanıcı isteğinde OSM'e gidilmez.
Kullanım (repo kökünde):
    pip install -r data/scripts/requirements.txt
    python data/scripts/yuruyus_agi.py [--tampon-m 1000]

Veri: © OpenStreetMap katkıcıları (ODbL). Atıf uygulamada gösterilir.
"""

import argparse
import logging
import time
from pathlib import Path

import osmnx as ox
from shapely.geometry import shape
from shapely.ops import unary_union

KOK = Path(__file__).resolve().parents[2]
SINIRLAR = KOK / "data" / "processed" / "mahalle_sinirlari_pilot.geojson"
CIKTI = KOK / "data" / "processed" / "yuruyus_agi.graphml"

log = logging.getLogger("yuruyus_agi")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tampon-m", type=float, default=1000.0, help="Pilot sınırının dışına tampon (m). Varsayılan 1000.")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    import json

    ozellikler = json.loads(SINIRLAR.read_text(encoding="utf-8"))["features"]
    ilceler = sorted({f["properties"]["ilce"] for f in ozellikler})
    log.info("Pilot ilçeler: %s (%d mahalle poligonu)", ", ".join(ilceler), len(ozellikler))

    birlesik = unary_union([shape(f["geometry"]) for f in ozellikler])
    # Tampon metre cinsinden: UTM 35N (İstanbul) üzerinde uygula, sonra WGS84'e dön.
    import geopandas as gpd

    g = gpd.GeoSeries([birlesik], crs="EPSG:4326").to_crs("EPSG:32635")
    g = g.buffer(args.tampon_m).to_crs("EPSG:4326")
    alan = g.iloc[0]

    log.info("OSM yaya ağı indiriliyor (tampon %.0f m)... birkaç dakika sürebilir.", args.tampon_m)
    t = time.time()
    G = ox.graph_from_polygon(alan, network_type="walk", simplify=True, retain_all=False, truncate_by_edge=True)
    log.info("İndirildi: %d düğüm, %d kenar (%.0f sn).", G.number_of_nodes(), G.number_of_edges(), time.time() - t)

    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    ox.save_graphml(G, filepath=CIKTI)
    boyut_mb = CIKTI.stat().st_size / 1_000_000
    log.info("Kaydedildi: %s (%.1f MB). Telefonda/backend'de yüklemek için dosya boyutuna bakın.", CIKTI, boyut_mb)
    log.info("Lisans: © OpenStreetMap katkıcıları (ODbL).")


if __name__ == "__main__":
    main()
