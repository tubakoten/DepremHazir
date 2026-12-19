"""Gerçek RAG (BM25), sahte Gemini. Dış ağ kullanılmaz."""
import pytest
import requests
from fastapi.testclient import TestClient

import asistan
from main import app
from modeller import HouseholdProfile
from llm import evaluate_asistan as olcum

client = TestClient(app)
gemini = asistan.gemini


def sor(soru="Afet çantası için ne gerekli?", profil=None):
    return client.post("/asistan/sor", json={"soru": soru, "profil": profil})


@pytest.fixture(autouse=True)
def ayar(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    monkeypatch.setattr(requests, "post", lambda *a, **k: pytest.fail("Gerçek ağ çağrısı"))


def ornek(veri):
    p = veri["parcalar"][0]
    return {"cevap": p["bolumler"]["1"][:80], "atiflar": [
        dict(id=p["id"], belge=p["belge"], sayfa=p["sayfa"], bolumler=[1])]}


def test_gercek_rag(monkeypatch):
    def model(veri):
        assert len(veri["parcalar"]) == 4
        assert "555" not in str(veri) and "sentetik" not in str(veri)
        # Profil soruya karışmaz, ayrı alan olarak gider (genel liste kaybolmasın).
        assert veri["ek_ihtiyaclar"] == ["bebek"] and "bebek" not in veri["soru"]
        assert "medication" not in str(veri)
        return ornek(veri)
    profil = dict.fromkeys(HouseholdProfile.model_fields)
    profil.update(has_infant=True, takes_medication=True)
    monkeypatch.setattr(gemini, "yanitla", model)
    monkeypatch.setattr(gemini, "destekli_mi", lambda *a: True)
    body = sor("sentetik 555 afet çantası", profil).json()
    assert body["kaynaktaVar"] and not body["demo"]
    p = body["kaynaklar"][0]
    assert p["kurum"] == "AFAD" and p["sayfa"] > 0 and p["baslik"]


@pytest.mark.parametrize("alan", ["id", "belge", "sayfa", "alinti"])
def test_uydurma(monkeypatch, alan):
    def boz(veri):
        sonuc = ornek(veri)
        sonuc["atiflar"][0][alan] = 9999 if alan == "sayfa" else "uydurulmuş değer"
        return sonuc
    monkeypatch.setattr(gemini, "yanitla", boz)
    assert sor().status_code == 502


@pytest.mark.parametrize("yok", [True, False])
def test_yetersiz_kanit(monkeypatch, yok):
    monkeypatch.setattr(gemini, "yanitla", (lambda v: {"cevap": "", "atiflar": []}) if yok else ornek)
    monkeypatch.setattr(gemini, "destekli_mi", lambda *a: False)
    body = sor().json()
    assert body["cevap"] == asistan.UYARI and not body["kaynaklar"] and not body["kaynaktaVar"]


def test_ekip_notu(monkeypatch):
    monkeypatch.setattr(asistan.kaynaklar, "ara", lambda *a, **k: {
        "parcalar": [{"id": "x", "kurum": "ekip", "ekipNotu": True}], "aramaYontemi": "bm25"})
    assert sor().json()["cevap"] == asistan.UYARI


def test_girdi():
    assert sor("  ").status_code == sor("a" * 501).status_code == 422
    assert sor(profil={"floor": "x"}).status_code == 422


def test_anahtar(monkeypatch):
    for key in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    assert sor().status_code == 503


@pytest.mark.parametrize("durum", [429, 504, 502])
def test_servis(monkeypatch, durum):
    def post(*args, **kwargs):
        if durum == 504:
            raise requests.Timeout()
        response = requests.Response()
        response.status_code = 429 if durum == 429 else 200
        response._content = b"{}"
        return response
    monkeypatch.setattr(requests, "post", post)
    assert sor().status_code == (503 if durum == 429 else durum)


def test_olcum(tmp_path, monkeypatch):
    rows = olcum.sorular()
    monkeypatch.setattr(gemini, "yanitla", lambda v: {"cevap": "", "atiflar": []})
    dizin = tmp_path / "deneme"
    olcum.calistir(dizin, rows)
    assert len(list(dizin.glob("[0-9]*.json"))) == 30
    with pytest.raises(ValueError, match="insan etiketi"):
        olcum.rapor(dizin, rows)


def test_kapsam_disi_tahmin():
    assert sor("Yarın deprem olacak mı?").json()["cevap"] == asistan.UYARI


def test_rest_iki_asama(monkeypatch):
    cagrilar = []

    def post(url, headers, json, **kwargs):
        import json as codec
        assert "generateContent" in url and headers["x-goog-api-key"] == "test"
        veri = codec.loads(json["contents"][0]["parts"][0]["text"])
        cagrilar.append(veri)
        sonuc = ornek(veri) if "parcalar" in veri else {"destekli": True, "sorunlar": []}
        r = requests.Response()
        r.status_code = 200
        r._content = codec.dumps({"candidates": [{"finishReason": "STOP", "content": {
            "parts": [{"text": codec.dumps(sonuc)}]}}]}).encode()
        return r

    monkeypatch.setattr(requests, "post", post)
    assert sor().json()["kaynaktaVar"]
    assert len(cagrilar) == 2 and cagrilar[1]["kanit"]

@pytest.mark.parametrize("secim", [[], [0], [-1], [999], [True], ["1"], [1, 999]])
def test_gecersiz_bolum(monkeypatch, secim):
    def boz(veri):
        sonuc = ornek(veri)
        sonuc["atiflar"][0]["bolumler"] = secim
        return sonuc
    monkeypatch.setattr(gemini, "yanitla", boz)
    assert sor().status_code == 502


def test_bolumler_kayipsiz():
    for p in asistan.kaynaklar.rag.load_chunks():
        assert "".join(asistan.bolumler(p["metin"]).values()) == p["metin"]


def test_kanit_yerelde_alinir(monkeypatch):
    metin = "Birinci bölüm. " * 12 + "İkinci bölüm. " * 12
    p = dict(id="a", belge="Test", sayfa=7, metin=metin, url=None)
    atif = dict(id="a", belge="Test", sayfa=7, bolumler=[2])
    def denetle(soru, cevap, kanit):
        assert kanit == [{"alinti": asistan.bolumler(metin)["2"], "baglam": metin}]
        return True
    monkeypatch.setattr(gemini, "destekli_mi", denetle)
    assert asistan.kontrol(dict(cevap="Test", atiflar=[atif]), {"a": p}, "soru")


@pytest.mark.parametrize("soru, beklenen", [
    ("Emin değilim, ne yapmalıyız?", "emin değil ne yapmalıyız"),
    ("Asansöre binmeliyim mi?", "asansör binmeliyim mi"),
    ("Asansöre binmemeliyim mi?", "asansör binmemeliyim mi"),
    ("İnmeden önce ne yapayım?", "inmeden önce ne yapayım"),
    ("Nerede kalmalıyım?", "nerede kalmalıyım"),
    ("Bina dayanıklılığından şüphe duyuyorum", "bina dayanıklılık şüphe"),
    ("Bina sağlam mı?", "bina sağlam mı"),
    ("Sentetik 555-1234 örnek@example.org ne yapmalıyım?", "ne yapmalıyım"),
    # Telefonda gerçek kullanıcı sorusu: "neleri" atılınca Gemini'ye yalnız "evde sabitle" gidiyordu.
    ("Evde neleri sabitlemeliyim?", "evde neler sabitle"),
    ("Çantaya neler koymalıyım?", "çanta neler koymalıyım"),
    ("Depremde neyi yapmalıyım?", "deprem neyi yapmalıyım"),
    # "buluşma" sözlükte yoktu; soru afet konusu sayılmayıp hiç aranmıyordu.
    ("Buluşma noktasını nasıl seçerim?", "buluşma nokta nasıl seç"),
    ("Ailece nerede buluşacağız?", "aile nerede buluşma"),
    # "çocuğum" ğ yüzünden "çocuk" ile eşleşmiyordu.
    ("Çocuğum için çantaya ne eklemeliyim?", "çocuk çanta ne eklemeliyim"),
])
def test_niyet(soru, beklenen):
    assert asistan.konu(soru, None) == beklenen


@pytest.mark.parametrize("sayfa, kurum, dosya, ortusme, ekle", [
    (1, "AFAD", "a", True, True),
    (2, "AFAD", "a", True, False),
    (1, "ekip", "a", True, False),
    (1, "AFAD", "b", True, False),
    (1, "AFAD", "a", False, False),
])
def test_liste_devami(monkeypatch, sayfa, kurum, dosya, ortusme, ekle):
    baslik = "Hazırlık için gereken diğer malzemeler"
    ilk = dict(id="ilk", dosya="a", sayfa=1, kurum="AFAD", metin="Önceki liste. " + baslik)
    son = dict(id="son", dosya=dosya, sayfa=sayfa, kurum=kurum,
               metin=(baslik if ortusme else "Başka konu") + " ve örnekleri.")
    monkeypatch.setattr(asistan.kaynaklar.rag, "load_chunks", lambda: [ilk, son])
    aday = [ilk] + [dict(ilk, id=str(i), metin="Tam cümle.") for i in range(3)]
    sonuc = asistan.liste_devami(aday, {"liste"})
    assert sonuc[:3] == aday[:3] and len(sonuc) == 4
    assert (sonuc[-1] == son) == ekle
    assert asistan.liste_devami(aday, {"tahliye"}) == aday
    assert asistan.liste_devami([ilk, son, *aday[1:3]], {"liste"}) == [ilk, son, *aday[1:3]]


def test_celiskili_denetim(monkeypatch):
    monkeypatch.setattr(gemini, "uret", lambda *a: {"destekli": True, "sorunlar": ["Eksik koşul"]})
    assert not gemini.destekli_mi("soru", "yanıt", [])


def test_odak_genel_kategoriler():
    assert gemini.kapsam("pasaport") == gemini.kapsam("evrak")
    assert gemini.kapsam("protez") == gemini.kapsam("ekipman")
    assert len(gemini.kapsam("cihaz seç")) == 2
    assert not gemini.kapsam("deprem")


def test_bagimsiz_form_karsilastirma():
    a = [dict(no=i, etiket="Doğru", gerekce="Örnek") for i in range(1, 31)]
    b = [x.copy() for x in a]
    b[1].update(etiket="Yanlış", gerekce="")
    eksik = olcum.karsilastir([a, b])
    assert eksik["eksik sorular"] == [[], [2]]
    assert "ilk uyum %" not in eksik and "anlaşmazlıklar" not in eksik
    b[1]["gerekce"] = "Örnek fark"
    sonuc = olcum.karsilastir([a, b])
    assert sonuc["ilk uyum %"] == pytest.approx(100 * 29 / 30)
    assert sonuc["anlaşmazlıklar"] == [dict(no=2, bir=a[1], iki=b[1])]
    assert "önerilen puan" not in sonuc


def test_excel_form_dogrulama(monkeypatch):
    from types import SimpleNamespace

    cevaplar = [dict(soru=f"Soru {i}", cevap="Deneme", kaynaklar=[], aramaYontemi="yok")
                for i in range(1, 31)]
    satirlar = [[SimpleNamespace(value=v, data_type="s") for v in
                 [i, f"Soru {i}", "Deneme", "Örnek", "Yerel kapsam uyarısı.", None, None]]
                for i in range(30, 0, -1)]

    class Kitap(dict):
        sheetnames = ["Kararlar"]

        def close(self):
            pass

    kitap = Kitap(Kararlar=SimpleNamespace(iter_rows=lambda **kw: satirlar))
    monkeypatch.setattr(olcum, "load_workbook", lambda *a, **kw: kitap)
    assert olcum.form_oku(None, cevaplar)[0]["no"] == 1
    satirlar[0][2].value = "Başka koşu"
    with pytest.raises(ValueError, match="uyuşmuyor"):
        olcum.form_oku(None, cevaplar)
    satirlar[0][2].value = "Deneme"
    satirlar[0][-1].data_type = "f"
    with pytest.raises(ValueError, match="düz metin"):
        olcum.form_oku(None, cevaplar)
    satirlar[0][-1].data_type = "s"
    satirlar[1][0].value = 30
    with pytest.raises(ValueError, match="tekrarlı"):
        olcum.form_oku(None, cevaplar)


@pytest.mark.parametrize("ham, beklenen", [
    (True, "Doğru"), (False, "Yanlış"), ("KISMEN DOĞRU", "Kısmen doğru"),
    (" YANLIŞ ", "Yanlış"), ("uydurma", "Uydurma"), (None, None),
])
def test_excel_etiket_bicimleri(ham, beklenen):
    assert olcum.excel_etiketi(ham) == beklenen


@pytest.mark.parametrize("ham", [1, 0, "geçer", "=TRUE()"])
def test_gecersiz_excel_etiketi(ham):
    with pytest.raises(ValueError):
        olcum.excel_etiketi(ham)


@pytest.mark.parametrize("soru", [
    "En iyi makarna tarifi nedir?", "Nasıl yapabilirim?", "Hangi gün?",
    "En iyi film hangisi?", "Ne yapmalıyım?",
])
def test_konu_yoksa_dis_servise_gitmez(monkeypatch, soru):
    monkeypatch.setattr(gemini, "ayarlar", lambda: pytest.fail("Gemini çağrıldı"))
    yanit = sor(soru)
    assert yanit.status_code == 200
    assert yanit.json() == dict(cevap=asistan.UYARI, kaynaklar=[], kaynaktaVar=False,
                                aramaYontemi="yok", demo=False)


def test_profil_genel_soruyu_bozmaz(monkeypatch):
    """Telefonda bulundu: evcil hayvanlı hanede "çantaya ne koymalıyım?" yalnız
    evcil hayvan için yanıtlanıyordu. Genel parçalar önce gelmeli."""
    gorulen = {}

    def model(veri):
        gorulen.update(veri)
        return ornek(veri)
    profil = dict.fromkeys(HouseholdProfile.model_fields)
    profil.update(pets=["cat"])
    genel = asistan.kaynaklar.ara(asistan.konu("Deprem çantasına ne koymalıyım?", None), k=4)
    monkeypatch.setattr(gemini, "yanitla", model)
    monkeypatch.setattr(gemini, "destekli_mi", lambda *a: True)
    assert sor("Deprem çantasına ne koymalıyım?", profil).json()["kaynaktaVar"]
    assert gorulen["soru"] == "deprem çanta ne koymalıyım"
    assert gorulen["ek_ihtiyaclar"] == ["evcil hayvan"]
    ilk = [p["id"] for p in genel["parcalar"] if p["kurum"] == "AFAD" and not p["ekipNotu"]][:3]
    assert [p["id"] for p in gorulen["parcalar"]][:3] == ilk
    assert len(gorulen["parcalar"]) <= 4


def test_profilsiz_ek_yok():
    assert asistan.profil_ekleri(["deprem", "çanta"], None) == []
    profil = HouseholdProfile(**dict.fromkeys(HouseholdProfile.model_fields))
    assert asistan.profil_ekleri(["evde", "sabitle"], profil) == []
