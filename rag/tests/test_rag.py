"""rag/ testleri:  python -m pytest rag/tests -q   (repo kökünden)"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import rag.build_chunks as bc  # noqa: E402
import rag.search as rs  # noqa: E402


# --------------------------------------------------------------------------- parçalama

def test_bozuk_kodlama_duzeltilir():
    assert bc.fix_encoding("kiëinin yaëamÈnÈ dièer éëitme êekil proÀli 50\x0560") == \
        "kişinin yaşamını diğer İşitme Şekil profili 50–60"


def test_gurultu_satirlari_ve_matbaa_izleri_silinir():
    raw = ("12.12.2026 12:16\n\nT.C. İçişleri Bakanlığı Afet ve Acil Durum Yönetimi Başkanlığı - Başlık\n\n"
           "Asıl metin burada.\n\nC\n\nM\n\nCY CMY\n\nK\n\n1 2 3\n\nhttps://www.afad.gov.tr/x?utm_source=y\n\n1/2\n\n"
           "ENGELLI GIRIS 2/27/11 1:58 PM Page 4\n\nSon cümle. Composite\n\n0212 455 56 00")
    out = bc.clean(raw)
    assert "Asıl metin burada." in out and "Son cümle." in out
    assert "0212 455 56 00" in out                       # telefon numarası silinmez
    for junk in ("12:16", "İçişleri", "https", "1/2", "Composite", "PM Page", "CMY", "1 2 3"):
        assert junk not in out, junk


def test_parca_boyu_ve_tasima():
    text = " ".join(f"Bu {i}. cümle biraz uzun bir örnek cümledir." for i in range(60))
    parts = bc.chunk_page(text)
    assert len(parts) > 1
    assert all(len(p) <= bc.MAX_CHARS for p in parts)
    # bir parçanın son cümlesi bir sonrakinin başına taşınır (en fazla ~OVERLAP_CHARS)
    for a, b in zip(parts, parts[1:]):
        last_sentence = bc.sentences(a)[-1]
        assert last_sentence in b[: bc.OVERLAP_CHARS + len(last_sentence)]
    assert "Bu 18. cümle" in text and any("Bu 18. cümle biraz uzun" in p for p in parts)   # "18." cümle sonu değil


@pytest.fixture(scope="module")
def chunks():
    return [json.loads(l) for l in (ROOT / "rag" / "data" / "chunks.jsonl").read_text(encoding="utf-8").splitlines()]


def test_chunks_dosyasi_tutarli(chunks):
    ids = [c["id"] for c in chunks]
    assert len(ids) == len(set(ids))
    assert set(c["dosya"] for c in chunks) == set(bc.BELGELER)
    for c in chunks:
        assert isinstance(c["sayfa"], int) and c["sayfa"] >= 1
        assert 0 < len(c["metin"]) <= bc.MAX_CHARS or c["kurum"] != "AFAD"
        assert not re.search(r"[Èëèéêù\x00-\x08]|Composite|utm_source", c["metin"]), c["id"]


def test_atlanan_sayfa_ve_ekip_notu(chunks):
    assert not any(c["dosya"] == "afad_engelliler_ilk_72_saat.pdf" and c["sayfa"] == 21 for c in chunks)
    notes = [c for c in chunks if c["kurum"] != "AFAD"]
    assert len(notes) == 1 and "112" in notes[0]["metin"] and notes[0]["belge"].startswith("Ekip notu")
    afad_text = " ".join(c["metin"] for c in chunks if c["kurum"] == "AFAD")
    assert "GÜNCELLEME (12.12.2026)" not in afad_text    # ekip notu AFAD metni gibi görünmesin


# --------------------------------------------------------------------------- arama

@pytest.fixture(autouse=True)
def temiz_onbellek(tmp_path, monkeypatch):
    monkeypatch.setattr(rs, "INDEX_DIR", tmp_path / "index")
    rs.get_index.cache_clear()
    yield
    rs.get_index.cache_clear()


def test_bm25_temel():
    res = rs.search("afet çantasına ne koymalıyım", k=4, backend="bm25")
    assert len(res) == 4
    assert [r["skor"] for r in res] == sorted((r["skor"] for r in res), reverse=True)
    assert res[0]["dosya"] == "afad_afet_cantasi.pdf" and res[0]["arka_uc"] == "bm25"
    assert {"id", "belge", "kurum", "dosya", "sayfa", "url", "metin", "skor"} <= set(res[0])
    assert rs.search("   ", backend="bm25") == []


def test_bm25_aksansiz_yazim_ayni_sonucu_verir():
    a = [r["id"] for r in rs.search("toplanma alanımı nereden öğrenirim", backend="bm25")]
    b = [r["id"] for r in rs.search("toplanma alanimi nereden ogrenirim", backend="bm25")]
    assert a == b


class FakeResp:
    def __init__(self, data, status=200):
        self._d, self.status_code, self.text = data, status, json.dumps(data)

    def json(self):
        return self._d

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


def fake_vec(text, dim=32):
    """Kelime torbası → sabit rastgele izdüşüm (testte anlamlı benzerlik için)."""
    v = np.zeros(dim)
    for t in rs.tokens(text):
        rng = np.random.default_rng(abs(hash(t)) % (2 ** 32))
        v += rng.standard_normal(dim)
    return v.tolist()


def test_ollama_onek_ve_onbellek(monkeypatch):
    calls = []

    def fake_post(url, json=None, timeout=None, **kw):
        calls.append(json)
        assert url.endswith("/api/embed") and json["model"] == "nomic-embed-text"
        return FakeResp({"embeddings": [fake_vec(t) for t in json["input"]]})

    monkeypatch.setattr(rs.requests, "post", fake_post)
    res = rs.search("afet çantası", k=3, backend="ollama:nomic-embed-text", fallback=False)
    assert len(res) == 3 and res[0]["arka_uc"] == "ollama:nomic-embed-text"
    doc_inputs = [t for c in calls[:-1] for t in c["input"]]
    assert all(t.startswith("search_document: ") for t in doc_inputs)
    assert calls[-1]["input"] == ["search_query: afet çantası"]
    n_before = len(calls)
    rs.get_index.cache_clear()                       # yeni süreç gibi: vektörler diskten gelmeli
    rs.search("afet çantası", k=3, backend="ollama:nomic-embed-text")   # indeks hazır → yedeğe düşmez
    assert len(calls) == n_before + 1                # yalnızca soru vektörlendi


def test_ollama_model_yoksa_anlasilir_hata(monkeypatch):
    monkeypatch.setattr(rs.requests, "post", lambda *a, **k: FakeResp({"error": "not found"}, 404))
    with pytest.raises(RuntimeError, match="ollama pull bge-m3"):
        rs.search("soru", backend="ollama:bge-m3", fallback=False)


def test_gemini_gorev_turleri(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    seen = []

    def fake_post(url, headers=None, json=None, timeout=None, **kw):
        assert url.endswith("gemini-embedding-001:batchEmbedContents") and headers["x-goog-api-key"] == "test"
        seen.extend(json["requests"])
        return FakeResp({"embeddings": [{"values": fake_vec(r["content"]["parts"][0]["text"])} for r in json["requests"]]})

    monkeypatch.setattr(rs.requests, "post", fake_post)
    rs.search("afet çantası", backend="gemini:gemini-embedding-001", fallback=False)
    docs = [r for r in seen if r["taskType"] == "RETRIEVAL_DOCUMENT"]
    queries = [r for r in seen if r["taskType"] == "RETRIEVAL_QUERY"]
    assert len(docs) == len(rs.load_chunks()) and all("title" in r for r in docs)
    assert len(queries) == 1 and "title" not in queries[0]


def test_gemini_anahtar_yoksa_anlasilir_hata(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        rs.search("soru", backend="gemini:gemini-embedding-001", fallback=False)


def test_dotenv_okunur_ama_terminaldekini_ezmez(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text('# yorum\nGEMINI_API_KEY="dosyadan"\nRAG_TEST_X=1\n', encoding="utf-8")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("RAG_TEST_X", "terminal")
    rs._load_dotenv(env)
    import os
    assert os.environ["GEMINI_API_KEY"] == "dosyadan"
    assert os.environ["RAG_TEST_X"] == "terminal"
    monkeypatch.delenv("GEMINI_API_KEY")


# --------------------------------------------------------------------------- yedeğe düşme

def test_varsayilan_gemini_ama_indeks_yoksa_beklemeden_bm25(monkeypatch):
    monkeypatch.delenv("RAG_BACKEND", raising=False)
    calls = []
    monkeypatch.setattr(rs.requests, "post", lambda *a, **k: calls.append(1))
    res = rs.search("afet çantasına ne koymalıyım")          # DEFAULT_BACKEND = gemini, indeks yok
    assert rs.DEFAULT_BACKEND.startswith("gemini") and res[0]["arka_uc"] == "bm25"
    assert calls == []                                       # 356 parça vektörlenmeye çalışılmadı


def test_indeks_hazir_ama_soru_sirasinda_ag_hatasi_bm25(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    def ok(url, headers=None, json=None, timeout=None, **kw):
        return FakeResp({"embeddings": [{"values": fake_vec(r["content"]["parts"][0]["text"])} for r in json["requests"]]})
    monkeypatch.setattr(rs.requests, "post", ok)
    rs.get_index("gemini:gemini-embedding-001")              # indeks kuruldu
    assert rs.index_ready("gemini:gemini-embedding-001")

    seen = {}
    def down(url, headers=None, json=None, timeout=None, **kw):
        seen["timeout"] = timeout
        raise rs.requests.ConnectionError("internet yok")
    monkeypatch.setattr(rs.requests, "post", down)
    res = rs.search("toplanma alanı", backend="gemini:gemini-embedding-001")
    assert res and all(r["arka_uc"] == "bm25" for r in res)
    assert seen["timeout"] <= 10                             # soru sırasında kısa zaman aşımı
    with pytest.raises(rs.requests.ConnectionError):
        rs.search("toplanma alanı", backend="gemini:gemini-embedding-001", fallback=False)


def test_soru_sirasinda_429_beklemeden_yedek(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(rs.requests, "post", lambda url, headers=None, json=None, timeout=None, **kw: FakeResp(
        {"embeddings": [{"values": fake_vec(r["content"]["parts"][0]["text"])} for r in json["requests"]]}))
    rs.get_index("gemini:gemini-embedding-001")
    sleeps = []
    monkeypatch.setattr(rs.time, "sleep", lambda s: sleeps.append(s))
    monkeypatch.setattr(rs.requests, "post", lambda *a, **k: FakeResp({"error": "quota"}, 429))
    res = rs.search("deprem çantası", backend="gemini:gemini-embedding-001")
    assert res[0]["arka_uc"] == "bm25" and sleeps == []


def test_eski_indeks_parmak_izi_gecerli():
    # Kod güncellemesinden önce oluşturulmuş indeksler (ör. Tuba'nın Mac'indeki Gemini indeksi) geçerli kalmalı
    assert rs.index_fingerprint("gemini:gemini-embedding-001") == rs.chunks_fingerprint() + "|"
    assert rs.index_fingerprint("ollama:nomic-embed-text") == rs.chunks_fingerprint() + "|search_document: "
