"""
POST /kaynaklar/ara testleri (#15). İnternete / Gemini'ye GİTMEZ: conftest.py RAG_BACKEND=bm25 yapar
(Tuba'nın .env'indeki anahtar ve hazır indeks testleri etkilemesin). Yedeğe düşme ayrıca denenir.
"""

import logging
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import kaynaklar
from main import app

TYPES_TS = Path(__file__).resolve().parents[2] / "mobile" / "src" / "data" / "types.ts"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _ts_alanlari(tip: str) -> set[str]:
    kaynak = TYPES_TS.read_text(encoding="utf-8")
    govde = re.search(rf"export type {tip} = \{{\n(.*?)\n\}};", kaynak, re.S).group(1)
    return set(re.findall(r"^  (\w+)\??:", govde, re.M))


def test_afet_cantasi_sorusu(client):
    r = client.post("/kaynaklar/ara", json={"soru": "afet çantasına ne koymalıyım", "k": 4})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["aramaYontemi"] == "bm25" and body["yedek"] is False
    assert len(body["parcalar"]) == 4
    ilk = body["parcalar"][0]
    assert ilk["belge"] == "Afet ve Acil Durum Çantası Nasıl Hazırlanmalı?" and ilk["sayfa"] == 1
    assert ilk["kurum"] == "AFAD" and ilk["ekipNotu"] is False and ilk["url"].startswith("https://")
    skorlar = [p["skor"] for p in body["parcalar"]]
    assert skorlar == sorted(skorlar, reverse=True)


def test_varsayilan_k_dort(client):
    assert len(client.post("/kaynaklar/ara", json={"soru": "toplanma alanı nerede"}).json()["parcalar"]) == 4


def test_ekip_notu_isaretli(client):
    body = client.post("/kaynaklar/ara", json={"soru": "tüm acil durumlar için tek numara 112", "k": 10}).json()
    notlar = [p for p in body["parcalar"] if p["ekipNotu"]]
    assert notlar and all(p["kurum"] == "DepremHazır ekibi" for p in notlar)
    assert all(p["kurum"] == "AFAD" for p in body["parcalar"] if not p["ekipNotu"])


def test_alan_adlari_types_ts_ile_ayni(client):
    body = client.post("/kaynaklar/ara", json={"soru": "deprem anında ne yapmalıyım"}).json()
    assert set(body) == _ts_alanlari("KaynakAramaSonucu")
    assert set(body["parcalar"][0]) == _ts_alanlari("KaynakParca")


@pytest.mark.parametrize("govde", [{"soru": "a"}, {"soru": "x" * 501}, {"soru": "deprem", "k": 0},
                                   {"soru": "deprem", "k": 11}, {}])
def test_gecersiz_istek_422(client, govde):
    assert client.post("/kaynaklar/ara", json=govde).status_code == 422


def test_soru_urlde_gitmez(client):
    assert client.get("/kaynaklar/ara", params={"soru": "deprem"}).status_code == 405


def test_gemini_ulasilamazsa_bm25_yedek_ve_soru_loglanmaz(client, monkeypatch, tmp_path, caplog):
    rag = kaynaklar.rag
    monkeypatch.setenv("RAG_BACKEND", "gemini:gemini-embedding-001")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(rag, "INDEX_DIR", tmp_path)          # indeks yok
    rag.get_index.cache_clear()
    soru = "annem diyalize giriyor çantaya ne koyalım"
    with caplog.at_level(logging.WARNING):
        r = client.post("/kaynaklar/ara", json={"soru": soru})
    rag.get_index.cache_clear()
    assert r.status_code == 200
    body = r.json()
    assert body["yedek"] is True and body["aramaYontemi"] == "bm25" and body["parcalar"]
    assert "diyaliz" not in caplog.text and soru not in caplog.text   # KVKK: soru log'a yazılmaz


def test_parca_dosyasi_yoksa_503(client, monkeypatch, tmp_path):
    rag = kaynaklar.rag
    monkeypatch.setattr(rag, "CHUNKS_PATH", tmp_path / "yok.jsonl")
    rag.load_chunks.cache_clear(); rag.get_index.cache_clear()
    try:
        r = client.post("/kaynaklar/ara", json={"soru": "deprem çantası"})
        assert r.status_code == 503 and "chunks.jsonl" in r.json()["detail"]
    finally:
        monkeypatch.undo()
        rag.load_chunks.cache_clear(); rag.get_index.cache_clear()
