import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture(scope="module")
def client():
    with TestClient(main.app) as c:
        yield c


def test_risk_explanation(client, monkeypatch):
    def fake_explain(risk, ilce_ortalamasi=None):
        assert risk["riskPuani"] == 49.96
        assert ilce_ortalamasi is not None
        return "Mahalle risk açıklaması."

    monkeypatch.setattr(
        main.risk_explain,
        "risk_explain",
        fake_explain
    )

    response = client.get(
        "/mahalleler/kadikoy-acibadem/risk/aciklama"
    )

    assert response.status_code == 200
    assert response.json() == {
        "aciklama": "Mahalle risk açıklaması."
    }


def test_risk_explanation_fallback(client, monkeypatch):
    monkeypatch.setattr(
        main.risk_explain,
        "risk_explain",
        lambda *args, **kwargs: None
    )

    response = client.get(
        "/mahalleler/kadikoy-acibadem/risk/aciklama"
    )

    assert response.status_code == 200
    assert response.json() == {"aciklama": None}


def test_risk_explanation_not_found(client):
    response = client.get(
        "/mahalleler/yok/risk/aciklama"
    )

    assert response.status_code == 404
