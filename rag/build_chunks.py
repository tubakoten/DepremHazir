"""
DepremHazır İstanbul — AFAD PDF'lerini arama için parçalara böler (#15).

    python rag/build_chunks.py            # repo kökünden
    python rag/build_chunks.py --kontrol  # parça istatistiği + bozuk karakter kontrolü

Girdi : data/afad/*.pdf  (İrem, #11; kaynaklar data/afad/KAYNAKLAR.md)
Çıktı : rag/data/chunks.jsonl  (repoya konur; backend PDF okumaz, bu dosyayı okur)

Her parça: id, dosya, belge (başlık), kurum, url, sayfa (fiziksel PDF sayfası, kapak = 1), metin.
Parça hiçbir zaman sayfa sınırını aşmaz; böylece cevapta "belge adı, s. N" kesin gösterilir.

Gereken: Poppler'ın pdftotext komutu (Mac: brew install poppler). pypdf ve pdfplumber
denendi: iki 2011 kitapçığında kelime ortalarına boşluk / (cid:…) ekliyorlar.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "data" / "afad"
OUT = Path(__file__).resolve().parent / "data" / "chunks.jsonl"

# Belge başlıkları ve bağlantılar: data/afad/KAYNAKLAR.md tablosundan.
BELGELER = {
    "afad_afet_cantasi.pdf": {
        "belge": "Afet ve Acil Durum Çantası Nasıl Hazırlanmalı?",
        "url": "https://www.afad.gov.tr/afet-ve-acil-durum-cantasi-nasil-hazirlanmali",
    },
    "afad_deprem_onlemleri.pdf": {
        "belge": "AFAD Uyarıyor: Deprem İçin Önlemlerinizi Alın",
        "url": "https://www.afad.gov.tr/afad-uyariyor-deprem-icin-onlemlerinizi-alin",
    },
    "afad_engelliler_ilk_72_saat.pdf": {
        "belge": "Engelliler İçin Depremde İlk 72 Saat",
        "url": "https://www.afad.gov.tr/kurumlar/afad.gov.tr/3471/xfiles/ilk72saatengelliler.pdf",
    },
    "afad_esya_sabitleme.pdf": {
        "belge": "Depreme Karşı Yapısal Olmayan Risklerin Azaltılması",
        "url": "https://www.afad.gov.tr/kurumlar/afad.gov.tr/3478/xfiles/yapisalolmayanriskler.pdf",
    },
    "afad_guvenli_yasam_deprem_guncel.pdf": {
        "belge": "Güvenli Yaşam 1 Eğitimi",
        "url": "https://cankiri.afad.gov.tr/kurumlar/cankiri.afad/dOKUMANLAR/Guvenli_Yasam_Klavuzu/gy_1_egitim_kitapcigi.pdf",
    },
    "afad_toplanma_alanlari.pdf": {
        "belge": "Afet ve Acil Durum Toplanma Alanları",
        "url": "https://burdur.afad.gov.tr/kurumlar/burdur.afad/Toplanma-Alanlari-Brosur.pdf",
    },
}

# İki 2011 kitapçığında (engelliler, eşya sabitleme) Türkçe harfler tutarlı biçimde yanlış
# kodlanmış: "kiëinin" = kişinin. Eşleme her iki belgede örnek kelimelerle doğrulandı.
TR_FIX = str.maketrans({"È": "ı", "ë": "ş", "è": "ğ", "é": "İ", "ê": "Ş", "ù": "ğ",
                        "\x05": "–", "\x06": "–"})   # kontrol karakteri tire yerine: "50\x0560" = 50–60
FI_LIGATURE = ("À", "fi")          # "proÀli" = profili
BROKEN_MARKERS = "Èëè"            # belgede çoksa düzeltme uygulanır

# İndekse alınmayan sayfalar (neden kayıtlı). Fiziksel PDF sayfası.
EXCLUDED_PAGES = {
    ("afad_engelliler_ilk_72_saat.pdf", 21):
        "kontrol listesi tablosu; metin katmanı kurtarılamaz (ı→2, ş/ğ/İ düşmüş, yazılar üst üste)",
}

# PDF'e ekip tarafından sonradan eklenmiş satırlar (AFAD metni değil). Ayrı parça olur ve kaynağı
# "Ekip notu" olarak gösterilir; asistan bunu AFAD'ın sözü gibi sunmasın.
TEAM_NOTE_RE = re.compile(r"^GÜNCELLEME \((\d{2}\.\d{2}\.\d{4})\):.*(?:\n.*Kaynak:\s*(\S+))?", re.MULTILINE)

MAX_CHARS = 800                    # ~250-300 token (Türkçe); 512 token sınırlı modellere de sığar
OVERLAP_CHARS = 150                # komşu parçaya taşınan son cümle(ler)
MIN_PAGE_CHARS = 40                # daha azı: yalnızca görsel olan sayfa


def pdf_pages(path: Path) -> list[str]:
    """pdftotext ile sayfa sayfa metin (\\f sayfa ayırıcı)."""
    out = subprocess.run(["pdftotext", "-enc", "UTF-8", str(path), "-"],
                         capture_output=True, text=True, check=True).stdout
    pages = out.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return pages


def fix_encoding(text: str) -> str:
    return text.translate(TR_FIX).replace(*FI_LIGATURE)


# Web sayfasından yazdırılmış PDF'lerdeki tarayıcı başlığı/alt bilgisi ve görsel artıkları
NOISE_LINE_RE = re.compile(
    r"^(\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}"                                  # "12.12.2026 12:16"
    r"|T\.C\. İçişleri Bakanlığı Afet ve Acil Durum Yönetimi Başkanlığı - .*"  # sekme başlığı
    r"|https?://\S+"                                                        # alt bilgideki URL
    r"|\d+/\d+"                                                             # "1/2"
    r"|\d{1,2}(?:\s+\d{1,2})*"                                              # görsel numaraları "1 2 3" (telefon numarası değil)
    r"|[•\s]+"                                                              # boş madde işaretleri
    r"|(?:(?:C|M|Y|K|CM|MY|CY|CMY)\s*)+"                                    # matbaa renk işaretleri, satır satır
    r"|\S+\.(?:indd|fh\d+)\b.*|.*\bPage \d+ Composite)$"                      # matbaa izleri ("engelli.indd 21")
)


# 2011 kitapçıklarının matbaa izleri metnin içine karışıyor:
# "ENGELLI GIRIS 2/27/11 1:58 PM Page 4 C Composite M Y CM MY CY CMY K"
PRINT_MARK_RES = [
    re.compile(r"(?:\b[A-Z]+ (?:GIRIS|KAPAK)(?:\.fh\d+)?|\bUntitled-\d+|\bS(?= \d))?\s*"
               r"\b\d{1,2}/\d{1,2}/\d{2} \d{1,2}:\d{2} [AP]M Page \d+\b"),
    re.compile(r"\bC? ?M Y CM MY CY CMY K\b"),
    re.compile(r"\bC Composite\b|\bComposite\b"),
    re.compile(r"\S+\.(?:indd|fh\d+)\b(?: \d+)?"),
]


def strip_print_marks(text: str) -> str:
    for rx in PRINT_MARK_RES:
        text = rx.sub(" ", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def clean(text: str) -> str:
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", text)          # kontrol karakterleri
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)                       # satır sonu heceleme
    paras = []
    for block in re.split(r"\n\s*\n", text):
        lines = [l.strip() for l in block.splitlines()
                 if l.strip() and not NOISE_LINE_RE.match(l.strip())]
        if not lines:
            continue
        joined = " ".join(lines)
        joined = re.sub(r"\s*•\s*", "\n• ", joined).strip()           # madde işaretleri ayrı satır
        joined = strip_print_marks(joined)
        if joined and not NOISE_LINE_RE.match(joined):
            paras.append(joined)
    # İz paragraf sınırına denk gelebiliyor ("C" bir paragrafta, "M Y CM…" sonrakinde): sayfa düzeyinde tekrar
    return "\n".join(strip_print_marks(p) for p in " \n ".join(paras).split("\n") if strip_print_marks(p)).strip()


# Nokta ile bitip cümle bitirmeyenler: sıra sayıları ("5. katta", "2. Adım") ve kısaltmalar
NO_SPLIT_END_RE = re.compile(r"(?:^|\s)(?:\d{1,3}|vb|vs|örn|bkz|no|s|sf|Dr|Prof|Doç|Mah|Cad|Sok|T\.C)\.$", re.IGNORECASE)


def sentences(text: str) -> list[str]:
    out = []
    for line in text.split("\n"):
        buf = ""
        for piece in re.split(r"(?<=[.!?:;])\s+", line):
            buf = f"{buf} {piece}".strip() if buf else piece.strip()
            if buf and not NO_SPLIT_END_RE.search(buf):
                out.append(buf); buf = ""
        if buf:
            out.append(buf)
    return [s for s in out if s]


def chunk_page(text: str) -> list[str]:
    """Cümleleri MAX_CHARS'a kadar paketler; son cümleler bir sonraki parçaya taşınır."""
    chunks, cur = [], []
    for s in sentences(text):
        while len(s) > MAX_CHARS:                                       # çok uzun cümle: böl
            cut = s.rfind(" ", 0, MAX_CHARS)
            cut = cut if cut > 0 else MAX_CHARS
            if cur:
                chunks.append(" ".join(cur)); cur = []
            chunks.append(s[:cut].strip()); s = s[cut:].strip()
        if cur and len(" ".join(cur + [s])) > MAX_CHARS:
            chunks.append(" ".join(cur))
            carry, size = [], 0
            for prev in reversed(cur):
                if size + len(prev) > OVERLAP_CHARS:
                    break
                carry.insert(0, prev); size += len(prev) + 1
            cur = carry
        cur.append(s)
    if cur:
        tail = " ".join(cur)
        if chunks and len(tail) < 200 and tail in chunks[-1]:
            pass                                                        # yalnızca taşınan kısım kaldıysa ekleme
        else:
            chunks.append(tail)
    return chunks


def build() -> list[dict]:
    if not shutil.which("pdftotext"):
        sys.exit("pdftotext bulunamadı. Mac: brew install poppler")
    rows = []
    for fname, meta in BELGELER.items():
        path = PDF_DIR / fname
        if not path.exists():
            sys.exit(f"PDF yok: {path}")
        pages = pdf_pages(path)
        whole = "".join(pages)
        broken = sum(whole.count(c) for c in BROKEN_MARKERS) > 50
        slug = fname.removeprefix("afad_").removesuffix(".pdf")
        for pno, raw in enumerate(pages, start=1):
            if (fname, pno) in EXCLUDED_PAGES:
                continue
            raw = fix_encoding(raw) if broken else raw
            for m in TEAM_NOTE_RE.finditer(raw):
                note = re.sub(r"\s+", " ", m.group(0)).strip()
                src = (m.group(2) or "").rstrip(".")
                rows.append({
                    "id": f"{slug}-s{pno}-ekip",
                    "dosya": fname,
                    "belge": f"Ekip notu ({m.group(1)})",
                    "kurum": "DepremHazır ekibi",
                    "url": ("https://" + src) if src and not src.startswith("http") else src,
                    "sayfa": pno,
                    "metin": note,
                })
            raw = TEAM_NOTE_RE.sub("", raw)
            text = clean(raw)
            if len(text) < MIN_PAGE_CHARS:
                continue
            for i, ch in enumerate(chunk_page(text), start=1):
                rows.append({
                    "id": f"{slug}-s{pno}-{i}",
                    "dosya": fname,
                    "belge": meta["belge"],
                    "kurum": "AFAD",
                    "url": meta["url"],
                    "sayfa": pno,
                    "metin": ch,
                })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kontrol", action="store_true", help="istatistik ve kalan bozuk karakter kontrolü")
    args = ap.parse_args()

    rows = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)} parça yazıldı: {OUT.relative_to(ROOT)}")

    if args.kontrol:
        from collections import Counter
        per_doc = Counter(r["dosya"] for r in rows)
        for d, n in per_doc.items():
            pages = len({r["sayfa"] for r in rows if r["dosya"] == d})
            print(f"  {d:40} {n:4} parça, {pages:3} sayfa")
        lens = sorted(len(r["metin"]) for r in rows)
        print(f"  uzunluk: min {lens[0]}, medyan {lens[len(lens)//2]}, maks {lens[-1]}")
        left = Counter(c for r in rows for c in r["metin"] if c in "ÈëèéêùÀ")
        print(f"  kalan bozuk karakter: {dict(left) or 'yok'}")
        digit_in_word = [(r["id"], w) for r in rows
                         for w in re.findall(r"\b\w*[a-zçğıöşü]2[a-zçğıöşü]\w*\b", r["metin"])]
        print(f"  harf yerine '2' şüphesi: {digit_in_word[:5] or 'yok'}")
        for (d, s), why in EXCLUDED_PAGES.items():
            print(f"  atlanan: {d} s.{s} — {why}")
        for r in rows:
            if r["kurum"] != "AFAD":
                print(f"  ekip notu: {r['id']} → {r['metin'][:90]}")


if __name__ == "__main__":
    main()
