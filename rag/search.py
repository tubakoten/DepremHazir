"""
DepremHazır İstanbul — AFAD kaynaklarında arama (#15). Asistan (#13) ve kişisel plan (#14) bunu kullanır.

    from rag.search import search
    for p in search("afet çantasına ne koymalıyım?", k=4):
        print(p["belge"], p["sayfa"], p["skor"], p["metin"][:80])

Arka uç (backend) seçenekleri — hepsi aynı arayüz:
    bm25                              modelsiz anahtar kelime araması (Türkçe: aksansız + 5 harf kök)
    ollama:nomic-embed-text           Ollama, yerel (İngilizce ağırlıklı model)
    ollama:nomic-embed-text-v2-moe    Ollama, yerel, çok dilli
    ollama:bge-m3                     Ollama, yerel, çok dilli
    gemini:gemini-embedding-001       Google Gemini API (GEMINI_API_KEY gerekir; repo kökündeki .env'den okunur)

Varsayılan: RAG_BACKEND ortam değişkeni, yoksa DEFAULT_BACKEND. Seçim evaluate_retrieval.py ölçümüyle yapıldı
(14 Aralık: gemini 25/25, bm25 ve bge-m3 23/25 → kural gereği gemini). Varsayılan arka uca ulaşılamazsa
(anahtar yok, internet yok, hız sınırı) arama FALLBACK_BACKEND'e (bm25) düşer; her sonuçta "arka_uc" yazar.

Parça vektörleri ilk kullanımda hesaplanıp rag/data/index/ altına yazılır (git'e girmez);
chunks.jsonl ya da model değişirse kendiliğinden yeniden hesaplanır.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np
import requests

HERE = Path(__file__).resolve().parent
CHUNKS_PATH = HERE / "data" / "chunks.jsonl"


def _load_dotenv(path: Path = HERE.parent / ".env") -> None:
    """Repo kökündeki .env'yi okur (GEMINI_API_KEY=… gibi). Terminalde tanımlı olan değişkenin üstüne yazmaz.
    .env git'e girmez (.gitignore); örnek: .env.example."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()
INDEX_DIR = HERE / "data" / "index"

DEFAULT_BACKEND = "gemini:gemini-embedding-001"   # ölçümle seçildi (bkz. rag/README.md)
FALLBACK_BACKEND = "bm25"                          # internet/anahtar yokken; modelsiz, her zaman çalışır
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta"

# Modelin beklediği ön ekler (model kartlarındaki kullanım). bge-m3 ön ek istemez.
PREFIXES = {
    "nomic-embed-text": ("search_query: ", "search_document: "),
    "nomic-embed-text-v2-moe": ("search_query: ", "search_document: "),
}


# ---------------------------------------------------------------------------
# Parçalar
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def load_chunks() -> tuple[dict, ...]:
    if not CHUNKS_PATH.exists():
        raise FileNotFoundError(f"{CHUNKS_PATH} yok. Önce: python rag/build_chunks.py")
    with CHUNKS_PATH.open(encoding="utf-8") as f:
        return tuple(json.loads(line) for line in f if line.strip())


def chunks_fingerprint() -> str:
    return hashlib.sha256(CHUNKS_PATH.read_bytes()).hexdigest()[:16]


def doc_text(c: dict) -> str:
    """Vektörlenen / aranan metin: belge başlığı + parça (başlık bağlam verir)."""
    return f"{c['belge']}\n{c['metin']}"


def result(c: dict, score: float, backend: str) -> dict:
    return {
        "id": c["id"], "belge": c["belge"], "kurum": c["kurum"], "dosya": c["dosya"],
        "sayfa": c["sayfa"], "url": c["url"], "metin": c["metin"], "skor": round(float(score), 4),
        "arka_uc": backend,
    }


# ---------------------------------------------------------------------------
# BM25 (modelsiz taban çizgisi)
# ---------------------------------------------------------------------------

_FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")
STOPWORDS = {
    "ve", "veya", "ile", "bir", "bu", "su", "o", "da", "de", "mi", "mu", "mı", "mü", "ne", "icin", "gibi",
    "en", "cok", "daha", "ama", "ise", "ki", "her", "olan", "olarak", "kadar", "sonra", "once", "ben",
    "benim", "biz", "siz", "onu", "nasil", "neden", "hangi", "var", "yok", "mi", "midir", "ya",
}
STEM_LEN = 5   # Türkçe ekler için basit kök: kelimenin ilk 5 harfi ("çantasına" -> "canta", "çantama" -> "canta")


def tokens(text: str) -> list[str]:
    t = text.replace("İ", "i").replace("I", "ı").lower().translate(_FOLD)
    return [w[:STEM_LEN] for w in re.findall(r"[a-z0-9]+", t) if w not in STOPWORDS and len(w) > 1]


class BM25:
    def __init__(self, chunks, k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.docs = [Counter(tokens(doc_text(c))) for c in chunks]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.lens) / len(self.lens)
        df = Counter(t for d in self.docs for t in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: str) -> np.ndarray:
        q = tokens(query)
        out = np.zeros(len(self.docs))
        for i, (d, L) in enumerate(zip(self.docs, self.lens)):
            s = 0.0
            for t in q:
                f = d.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * L / self.avg))
            out[i] = s
        return out


# ---------------------------------------------------------------------------
# Embedding arka uçları
# ---------------------------------------------------------------------------

def _ollama_embed(model: str, texts: list[str], batch: int = 16, timeout: float = 300) -> np.ndarray:
    vecs = []
    for i in range(0, len(texts), batch):
        try:
            r = requests.post(f"{OLLAMA_URL}/api/embed",
                              json={"model": model, "input": texts[i:i + batch], "truncate": True}, timeout=timeout)
        except requests.ConnectionError as e:
            raise RuntimeError("Ollama'ya bağlanılamadı. Ollama açık mı?") from e
        if r.status_code == 404:
            raise RuntimeError(f"Model yok: ollama pull {model}")
        r.raise_for_status()
        vecs.extend(r.json()["embeddings"])
    return np.asarray(vecs, dtype=np.float32)


def _gemini_embed(model: str, texts: list[str], task: str, titles: list[str] | None = None,
                  dim: int = 768, batch: int = 50, retries: int = 5, timeout: float = 120) -> np.ndarray:
    """İndeks oluştururken 429'da bekleyip tekrar dener; soru sırasında (retries=0) beklemez, hata verir."""
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY ortam değişkeni yok.")
    vecs = []
    for i in range(0, len(texts), batch):
        reqs = []
        for j, t in enumerate(texts[i:i + batch]):
            req = {"model": f"models/{model}", "content": {"parts": [{"text": t}]},
                   "taskType": task, "outputDimensionality": dim}
            if titles and task == "RETRIEVAL_DOCUMENT":
                req["title"] = titles[i + j]
            reqs.append(req)
        for attempt in range(retries + 1):                 # ücretsiz katmanda 429 olabilir
            r = requests.post(f"{GEMINI_URL}/models/{model}:batchEmbedContents",
                              headers={"x-goog-api-key": key}, json={"requests": reqs}, timeout=timeout)
            if r.status_code != 429 or attempt == retries:
                break
            time.sleep(2 ** attempt * 5)
        if r.status_code >= 400:
            raise RuntimeError(f"Gemini hata {r.status_code}: {r.text[:300]}")
        vecs.extend(e["values"] for e in r.json()["embeddings"])
    return np.asarray(vecs, dtype=np.float32)


def _normalize(m: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(m, axis=-1, keepdims=True)
    return m / np.where(n == 0, 1, n)


def index_path(backend: str) -> Path:
    return INDEX_DIR / f"{re.sub(r'[^\w.-]', '_', backend)}.npz"


def index_fingerprint(backend: str) -> str:
    model = backend.partition(":")[2]
    return chunks_fingerprint() + "|" + PREFIXES.get(model, ("", ""))[1]


def index_ready(backend: str) -> bool:
    """Parça vektörleri diskte ve güncel mi (chunks.jsonl ya da model değişmemiş)."""
    if backend == "bm25":
        return True
    path = index_path(backend)
    if not path.exists():
        return False
    data = np.load(path, allow_pickle=False)
    return str(data["fingerprint"]) == index_fingerprint(backend) and len(data["ids"]) == len(load_chunks())


class EmbeddingIndex:
    def __init__(self, backend: str, chunks):
        self.backend, self.chunks = backend, chunks
        self.provider, _, self.model = backend.partition(":")
        if self.provider not in ("ollama", "gemini") or not self.model:
            raise ValueError(f"Bilinmeyen arka uç: {backend}")
        self.q_prefix, self.d_prefix = PREFIXES.get(self.model, ("", ""))
        self.matrix = self._load_or_build()

    def _embed(self, texts: list[str], is_query: bool) -> np.ndarray:
        if self.provider == "ollama":
            prefix = self.q_prefix if is_query else self.d_prefix
            return _ollama_embed(self.model, [prefix + t for t in texts], timeout=30 if is_query else 300)
        if is_query:
            return _gemini_embed(self.model, texts, "RETRIEVAL_QUERY", retries=0, timeout=10)
        return _gemini_embed(self.model, [c["metin"] for c in self.chunks], "RETRIEVAL_DOCUMENT",
                             titles=[c["belge"] for c in self.chunks])

    def _load_or_build(self) -> np.ndarray:
        INDEX_DIR.mkdir(parents=True, exist_ok=True)
        path, fp = index_path(self.backend), index_fingerprint(self.backend)
        if index_ready(self.backend):
            return np.load(path, allow_pickle=False)["vectors"]
        t0 = time.perf_counter()
        vecs = _normalize(self._embed([doc_text(c) for c in self.chunks], is_query=False))
        np.savez(path, vectors=vecs, ids=np.array([c["id"] for c in self.chunks]), fingerprint=np.array(fp))
        self.build_seconds = time.perf_counter() - t0
        return vecs

    def scores(self, query: str) -> np.ndarray:
        q = _normalize(self._embed([query], is_query=True))[0]
        return self.matrix @ q


# ---------------------------------------------------------------------------
# Ortak arayüz
# ---------------------------------------------------------------------------

@lru_cache(maxsize=8)
def get_index(backend: str):
    chunks = load_chunks()
    return BM25(chunks) if backend == "bm25" else EmbeddingIndex(backend, chunks)


def _ranked(soru: str, k: int, backend: str) -> list[dict]:
    s = get_index(backend).scores(soru)
    top = np.argsort(-s, kind="stable")[:k]
    chunks = load_chunks()
    return [result(chunks[i], s[i], backend) for i in top]


def search(soru: str, k: int = 4, backend: str | None = None, fallback: bool = True) -> list[dict]:
    """Soruya en yakın k parça: [{id, belge, kurum, dosya, sayfa, url, metin, skor, arka_uc}], skora göre azalan.

    backend verilmezse RAG_BACKEND / DEFAULT_BACKEND kullanılır. O arka uca ulaşılamazsa ve fallback=True ise
    FALLBACK_BACKEND (bm25) ile aranır; hangisinin kullanıldığı her sonucun "arka_uc" alanında yazar.
    Ölçümde (evaluate_retrieval.py) fallback=False: bir arka uç çalışmazsa sonuç karışmasın, hata versin.

    Skor ölçeği arka uca göre değişir (BM25: 0..∞, embedding: kosinüs -1..1); arka uçlar arasında
    karşılaştırılmaz. "Kaynakta yok" kararı skor eşiğiyle değil, cevabı üreten modelde verilmeli.
    """
    backend = backend or os.environ.get("RAG_BACKEND", DEFAULT_BACKEND)
    if not soru or not soru.strip():
        return []
    if fallback and not index_ready(backend):
        # Kullanıcı isteği sırasında dakikalarca vektörleme yapılmaz: indeks önceden kurulur
        # (python rag/search.py --indeks). Hazır değilse beklemeden yedeğe düş.
        _log_fallback(backend, RuntimeError("indeks hazır değil"))
        return _ranked(soru, k, FALLBACK_BACKEND)
    try:
        return _ranked(soru, k, backend)
    except (RuntimeError, requests.RequestException, KeyError, ValueError) as e:
        if not fallback or backend == FALLBACK_BACKEND:
            raise
        _log_fallback(backend, e)
        return _ranked(soru, k, FALLBACK_BACKEND)


def _log_fallback(backend: str, err: Exception) -> None:
    # Soru metni loglanmaz (KVKK); yalnızca hangi arka ucun neden düştüğü.
    import logging
    logging.getLogger("rag").warning("RAG arka ucu %s kullanılamadı (%s: %s); %s ile arandı.",
                                     backend, type(err).__name__, str(err)[:80], FALLBACK_BACKEND)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="AFAD kaynaklarında ara")
    ap.add_argument("soru", nargs="?")
    ap.add_argument("-k", type=int, default=4)
    ap.add_argument("--backend", default=None)
    ap.add_argument("--indeks", action="store_true",
                    help="parça vektörlerini önceden hesapla (Gemini ~3-4 dk, bir kez; chunks.jsonl değişince tekrar)")
    a = ap.parse_args()
    b = a.backend or os.environ.get("RAG_BACKEND", DEFAULT_BACKEND)
    if a.indeks:
        t0 = time.perf_counter()
        get_index(b)
        print(f"{b}: indeks hazır ({index_path(b) if b != 'bm25' else 'bellekte'}), {time.perf_counter() - t0:.1f} sn")
    if a.soru:
        for i, p in enumerate(search(a.soru, a.k, a.backend), 1):
            print(f"{i}. [{p['skor']}] {p['belge']}, s.{p['sayfa']} ({p['id']}, {p['arka_uc']})")
            print(f"   {p['metin'][:200]}")
    elif not a.indeks:
        ap.error("soru ya da --indeks gerekli")
