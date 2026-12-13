"""
geocode_toplanma.py testleri — internet ve OSM gerektirmez.
Çalıştırma (repo kökünden):  python -m pytest -q data/scripts/tests
"""

import sys
from pathlib import Path

from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import geocode_toplanma as g  # noqa: E402


def test_norm_turkce_ve_bosluksuz():
    assert g.norm("İSTİKLAL Cad.") == g.norm("istiklal cad")
    assert g.norm("CUMHURİYETPARKI") == g.norm("Cumhuriyet Parkı")


def test_kademe():
    assert g.kademe("ORHANGAZİANADOLUİ.H.L.") == {"imamhatip", "lise"}
    assert g.kademe("Orhangazi İlkokulu") == {"ilkokul"}
    assert g.kademe("Akasya Parkı") == frozenset()


def test_uyumlu_tur_ve_kademe():
    assert g.uyumlu("ORHANGAZİANADOLUİ.H.L.", "Orhangazi Anadolu İmam Hatip Lisesi")
    assert not g.uyumlu("ORHANGAZİ İLKOKULU", "Orhangazi Anadolu Lisesi")  # farklı kademe
    assert not g.uyumlu("Atatürk Parkı", "ATATÜRK İLKOKULU")  # park ↔ okul
    assert g.uyumlu("EKİN PARK", "Ekin Parkı")


def test_benzerlik():
    assert g.benzerlik("AKASYA PARKI", "Akasya Parkı") == 1.0
    assert g.benzerlik("ORHANGAZİANADOLUİ.H.L.", "Orhangazi Anadolu İmam Hatip Lisesi") >= g.ESIK_KABUL
    assert g.benzerlik("EKİN PARK", "Ekim Parkı") < g.ESIK_KABUL


def test_alan_m2_yaklasik():
    # 0.001° × 0.001° kare İstanbul enleminde ≈ 84 m × 110 m ≈ 9.270 m²
    kare = Polygon([(29.0, 41.0), (29.001, 41.0), (29.001, 41.001), (29.0, 41.001)])
    assert 9000 < g.alan_m2(kare) < 9500


def _kayit(ad, mahalle_uavt="1"):
    return g.Kayit("T-1", "Kadıköy", "X", ad, None, None, None, None, None, None, mahalle="X", mahalle_uavt=mahalle_uavt)


def _osm(id_, ad, etiket, kare):
    return g.OsmAlan(f"way/{id_}", ad, {etiket}, Polygon(kare))


MAH = {"1": Polygon([(29.0, 41.0), (29.01, 41.0), (29.01, 41.01), (29.0, 41.01)])}
ICERDE = [(29.004, 41.004), (29.005, 41.004), (29.005, 41.005), (29.004, 41.005)]
UZAKTA = [(29.1, 41.1), (29.101, 41.1), (29.101, 41.101), (29.1, 41.101)]


def test_eslestir_dogru_mahalledeki_parki_secer():
    k = _kayit("AKASYA PARKI")
    osm = [_osm(1, "Akasya Parkı", ("leisure", "park"), UZAKTA), _osm(2, "Akasya Parkı", ("leisure", "park"), ICERDE)]
    g.eslestir(k, osm, MAH)
    assert k.osm_id == "way/2" and k.konum_kaynagi == "osm" and k.alan_m2 > 0


def test_eslestir_turu_uymayani_almaz():
    k = _kayit("HÜRRİYET PARKI")
    g.eslestir(k, [_osm(1, "Hürriyet İlkokulu", ("amenity", "school"), ICERDE)], MAH)
    assert k.enlem is None and k.osm_id == ""


def test_eslestir_belirsizse_tahmin_etmez():
    k = _kayit("YILDIZ PARKI")
    osm = [_osm(1, "Yıldız Parkı", ("leisure", "park"), ICERDE), _osm(2, "Yıldız Parkı Bahçesi", ("leisure", "garden"), ICERDE)]
    g.eslestir(k, osm, MAH)
    assert k.enlem is None and "belirsiz" in k.neden


def test_belediye_koordinati_osm_ile_ezilmez():
    k = _kayit("AKASYA PARKI")
    k.enlem, k.boylam, k.konum_kaynagi = 41.0099, 29.0099, "belediye"
    g.eslestir(k, [_osm(2, "Akasya Parkı", ("leisure", "park"), ICERDE)], MAH)
    assert (k.enlem, k.konum_kaynagi) == (41.0099, "belediye") and k.alan_m2 > 0  # sadece m² eklenir


def test_gercek_excel_hatali_enlemler_duzelir():
    kayitlar, onceki = g.excel_oku()
    assert len(kayitlar) == 352
    for k in kayitlar:
        g.hatali_enlem_duzelt(k, onceki)
    duz = {k.alan_adi: k.enlem for k in kayitlar if k.duzeltme}
    assert duz == {"Bomaç Sokak Parkı": 40.936054, "Güvercinlik Parkı": 40.934603}


def test_ilkogretim_eski_adi_ilkokul_ve_ortaokulla_uyumlu():
    assert g.uyumlu("HASAN ŞADOĞLU ORTAOKULU", "Hasan Şadoğlu İlköğretim Okulu")
    assert g.uyumlu("ALTAYÇEŞME İLKOKULU", "Altayçeşme İlköğretim Okulu")
    assert not g.uyumlu("MALTEPE FEN LİSESİ", "Maltepe İlköğretim Okulu")
    assert g.benzerlik("GÜZİDE YILMAZ İLKOKULU", "Güzide Yılmaz İlköğretim Okulu") >= g.ESIK_KABUL


def test_yer_adi_oneki_atilir():
    onek = [g.norm("Göztepe"), g.norm("Kadıköy"), "istanbul"]
    assert g.benzerlik("İHSAN KURŞUNOĞLU ANADOLU LİSESİ", "Göztepe İhsan Kurşunoğlu Anadolu Lisesi") < g.ESIK_KABUL
    assert g.benzerlik("İHSAN KURŞUNOĞLU ANADOLU LİSESİ", "Göztepe İhsan Kurşunoğlu Anadolu Lisesi", onek) == 1.0
    # mahalle adının kendisi okul adıysa önek atılmaz (geriye ad kalmaz)
    assert g._onek_at(g.cekirdek("Göztepe İlkokulu"), onek) == "goztepe"


def test_avlusu_genel_kelime():
    assert g.benzerlik("TEPE CAMİİ AVLUSU", "Tepe Camii") == 1.0


def test_mahalleye_sadece_degen_alan_alinmaz():
    # Adı birebir aynı ama poligonu mahallenin dışında olup sınıra değen kampüs seçilmemeli
    k = _kayit("MEDENİYET ÜNİVERSİTESİ")
    disarida = [(29.009, 41.004), (29.03, 41.004), (29.03, 41.006), (29.009, 41.006)]  # çoğu mahalle dışında
    g.eslestir(k, [_osm(1, "Medeniyet Üniversitesi", ("amenity", "university"), disarida)], MAH)
    assert k.enlem is None


def test_cami_poligonundan_m2_alinmaz():
    # OSM'de cami poligonu binadır, avlu değil: konum alınır, m² null kalır
    k = _kayit("AHMET SÜT CAMİİ")
    g.eslestir(k, [_osm(1, "Ahmet Süt Camii", ("amenity", "place_of_worship"), ICERDE)], MAH)
    assert k.konum_kaynagi == "osm" and k.alan_m2 is None
