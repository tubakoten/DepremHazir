"""
POST /hane/cikar testleri. Ollama ÇALIŞTIRILMAZ: requests.post taklit edilir,
ama LLM çıktısından profile giden yol (clean_members, derive_profile, şema) gerçek extract.py kodudur.
"""

import json
import re
from pathlib import Path

import pytest
import requests
from fastapi.testclient import TestClient

import extract
from main import app

TYPES_TS = Path(__file__).resolve().parents[2] / "mobile" / "src" / "data" / "types.ts"
METIN = "4 kişiyiz, eşim, 8 aylık bebeğim ve babaannem. Babaannem düzenli ilaç kullanıyor. 3. kattayız."

# qwen2.5:3b'nin bu metin için vereceği türden bir hibrit ara çıktı
LLM_CIKTISI = {
    "members": [
        {"relation": "ben", "age": None, "lives": "sürekli"},
        {"relation": "eş", "age": None, "lives": "sürekli"},
        {"relation": "bebek", "age": 8, "lives": "sürekli"},  # "8 aylık" → model 8 yaş yazdı; kod 0 yapmalı
        {"relation": "nine", "age": None, "lives": "sürekli"},
        {"relation": "kayınpeder", "age": 70, "lives": "sürekli"},  # metinde yok → kod atmalı
    ],
    "pregnant": None,
    "mobility_impaired": None,
    "sensory_impaired": None,
    "other_special_needs": None,
    "takes_medication": True,
    "power_or_treatment_dependent": None,
    "special_diet": None,
    "pets": None,
    "floor": 3,
}


class _Cevap:
    def __init__(self, icerik: str):
        self._icerik = icerik

    def raise_for_status(self):
        pass

    def json(self):
        return {"message": {"content": self._icerik}}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _ollama(monkeypatch, davranis):
    monkeypatch.setattr(extract.requests, "post", lambda *a, **k: davranis())


def test_gercek_hibrit_kod_yolu(client, monkeypatch):
    _ollama(monkeypatch, lambda: _Cevap(json.dumps(LLM_CIKTISI, ensure_ascii=False)))
    r = client.post("/hane/cikar", json={"metin": METIN})
    assert r.status_code == 200, r.text
    body = r.json()
    p = body["profil"]
    assert p["household_size"] == 4  # metindeki "4 kişiyiz"
    assert p["has_infant"] is True  # "8 aylık" → 0 yaş
    assert p["has_elderly"] is True  # babaanne/nine
    assert p["takes_medication"] is True and p["floor"] == 3
    assert "pregnant" in body["eksikAlanlar"] and "household_size" not in body["eksikAlanlar"]
    assert body["uyarilar"] == [] and body["model"] == extract.DEFAULT_MODEL


def test_ollama_kapali_503(client, monkeypatch):
    def hata():
        raise requests.ConnectionError("Connection refused")

    _ollama(monkeypatch, hata)
    r = client.post("/hane/cikar", json={"metin": METIN})
    assert r.status_code == 503 and "kullanılamıyor" in r.json()["detail"]


def test_zaman_asimi_503(client, monkeypatch):
    def hata():
        raise requests.ReadTimeout("Read timed out. (read timeout=20)")

    _ollama(monkeypatch, hata)
    r = client.post("/hane/cikar", json={"metin": METIN})
    assert r.status_code == 503 and "zamanında" in r.json()["detail"]


def test_bozuk_cikti_502(client, monkeypatch):
    _ollama(monkeypatch, lambda: _Cevap("bu json değil"))
    r = client.post("/hane/cikar", json={"metin": METIN})
    assert r.status_code == 502 and "Formla" in r.json()["detail"]


def test_tek_kisilik_hane_uyarisi(client, monkeypatch):
    cikti = {**LLM_CIKTISI, "members": [{"relation": "ben", "age": None, "lives": "sürekli"},
                                        {"relation": "bebek", "age": 0, "lives": "sürekli"}],
             "takes_medication": None, "floor": None}
    _ollama(monkeypatch, lambda: _Cevap(json.dumps(cikti, ensure_ascii=False)))
    r = client.post("/hane/cikar", json={"metin": "Tek başıma yaşıyorum, bir de bebeğim var."})
    assert r.status_code == 200
    assert any("Tek kişilik" in u for u in r.json()["uyarilar"])


def test_kisa_metin_422(client):
    assert client.post("/hane/cikar", json={"metin": "ben"}).status_code == 422


def _ts_alanlari(tip: str) -> set[str]:
    kaynak = TYPES_TS.read_text(encoding="utf-8")
    govde = re.search(rf"export type {tip} = \{{\n(.*?)\n\}};", kaynak, re.S).group(1)
    return set(re.findall(r"^  (\w+)\??:", govde, re.M))


def test_alan_adlari_types_ts_ile_ayni(client, monkeypatch):
    _ollama(monkeypatch, lambda: _Cevap(json.dumps(LLM_CIKTISI, ensure_ascii=False)))
    body = client.post("/hane/cikar", json={"metin": METIN}).json()
    assert set(body) == _ts_alanlari("HaneCikarimSonucu")
    assert set(body["profil"]) == _ts_alanlari("HouseholdProfile")
    assert set(body["profil"]) == set(extract.FIELDS)  # şema ile de aynı
