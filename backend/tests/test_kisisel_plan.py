import json
from types import SimpleNamespace

import pytest
import requests
from fastapi.testclient import TestClient

import main
from llm import kisisel_plan as plan
from modeller import PlanProfili


@pytest.fixture(scope="module")
def client():
    with TestClient(main.app) as c:
        yield c


@pytest.fixture(autouse=True)
def ayarlar(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    monkeypatch.setattr(plan, "_onbellek", {})
    monkeypatch.setattr(requests, "post", lambda *a, **kw: pytest.fail("Dış ağ çağrısı"))


def istek(**profil):
    return {"profil": {**dict.fromkeys(PlanProfili.model_fields), **profil},
            "onaylandi": True, "uavtKodu": "40509"}


def test_bebek_ve_yalniz(client):
    a = client.post("/plan", json=istek(household_size=1)).json()
    b = client.post("/plan", json=istek(household_size=3, has_infant=True)).json()
    assert len(b["bolumler"]) == 4 and a["riskSinifi"] == 3
    assert "Bebe" in str(b) and "Bebe" not in str(a)
    assert "destek" in str(a)
    assert len(plan.kanitlar()) == len(plan.KONULAR)


def test_kaynaklar(client):
    veriler = {k: True for k in PlanProfili.model_fields}
    veriler.update(pets=["cat"], household_size=4, floor=3)
    cevap = client.post("/plan", json=istek(**veriler)).json()
    parcalar = {p["id"]: p for p in plan.rag.load_chunks()}
    assert len(cevap["bolumler"][-1]["maddeler"]) >= 10
    for b in cevap["bolumler"]:
        for m in b["maddeler"]:
            p = parcalar[m["kaynakId"]]
            assert p["kurum"] == "AFAD"
            assert (m["belge"], m["sayfa"]) == (p["belge"], p["sayfa"])
            assert any(alinti in p["metin"] and m["metin"] in secim
                       for alinti, *secim in plan.KONULAR.values())


def test_risk_onceligi(client):
    x = istek()
    x["uavtKodu"] = main.DB.mahalleler["avcilar-ambarli"].uavtKodu
    assert client.post("/plan", json=x).json()["bolumler"][0]["baslik"] == "Ev içi güvenlik"


@pytest.mark.parametrize("alan,deger,kod", [
    ("onaylandi", False, 422), ("onaylandi", "true", 422), ("uavtKodu", "x", 422),
    ("uavtKodu", "999999999", 404), ("metin", "örnek", 422)])
def test_gecersiz(client, alan, deger, kod):
    assert client.post("/plan", json={**istek(), alan: deger}).status_code == kod


def test_kanitsiz(client, monkeypatch):
    monkeypatch.setattr(plan.rag, "search", lambda *a, **kw: [])
    assert client.post("/plan", json=istek()).status_code == 503


@pytest.mark.parametrize("mod", ["basarili", "kesinti", "uydurma"])
def test_gemini(client, monkeypatch, mod):
    calls = []

    def post(url, **kwargs):
        data = kwargs["json"]
        assert "40509" not in str(data) and "household_size" not in str(data)
        assert set(json.loads(data["contents"][0]["parts"][0]["text"])) == set(plan.KONULAR)
        calls.append(url)
        if mod == "kesinti":
            raise requests.Timeout()
        metin = json.dumps(dict.fromkeys(plan.KONULAR, "1" if mod == "basarili" else "uydurma"))
        aday = {"finishReason": "STOP", "content": {"parts": [{"text": metin}]}}
        return SimpleNamespace(status_code=200, json=lambda: {"candidates": [aday]})

    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    for p in [istek(takes_medication=True), istek(household_size=1)]:
        sonuc = client.post("/plan", json=p).json()
        assert "uydurma" not in str(sonuc)
        assert sonuc["yontem"] == ("gemini" if mod == "basarili" else "yerel")
    assert len(calls) == (1 if mod == "basarili" else 2)
