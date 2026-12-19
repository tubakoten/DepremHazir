"""Issue #13: sabit Excel seti, açıkça seçilen canlı koşu, bağımsız insan puanları."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import asistan
from modeller import AsistanIstek, AsistanCevap
from rag.search import chunks_fingerprint

PUAN = {"Doğru": 2, "Kısmen doğru": 1, "Yanlış": 0, "Uydurma": -1}


def sorular():
    wb = load_workbook(ROOT / "data/asistan_test.xlsx", read_only=True, data_only=True)
    try:
        rows = list(wb["Asistan Test"].iter_rows(min_row=2, values_only=True))
    finally:
        wb.close()
    if ([r[0] for r in rows] != list(range(1, 31)) or
            [r[5] for r in rows] != ["kaynakta var"] * 25 + ["kaynakta yok"] * 5):
        raise ValueError("Test seti veya sırası değişmiş.")
    return rows


def kaydet(path, obj):
    with path.open("x", encoding="utf8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def calistir(dizin, rows):
    _, model = asistan.gemini.ayarlar()
    dizin.mkdir(parents=True, exist_ok=False)
    kaydet(dizin / "kosul.json", dict(model=model, kaynak=chunks_fingerprint(), profil=None))
    for no, soru, *_ in rows:
        # Referans cevap ve belge modele verilmez. Hatalı istek puanlanmaz.
        cevap = AsistanCevap.model_validate(asistan.sor(AsistanIstek(soru=soru)))
        kaydet(dizin / f"{no}.json", dict(no=no, soru=soru, **cevap.model_dump()))
    for ad in ("bir", "iki", "nihai"):
        kaydet(dizin / f"{ad}.json", [dict(no=r[0], etiket="", gerekce="") for r in rows])


def yanitlari_oku(dizin, rows):
    def oku(ad):
        return json.loads((dizin / f"{ad}.json").read_text(encoding="utf8"))
    cevaplar = [oku(str(r[0])) for r in rows]
    if any(c["soru"] != r[1] or c["demo"] for c, r in zip(cevaplar, rows)):
        raise ValueError("Cevaplar test setiyle uyumlu değil.")
    yontem = {c["aramaYontemi"] for c in cevaplar} - {"yok"}
    if len(yontem) != 1:
        raise ValueError("Arama koşulları karışık. Sabit yöntemle tekrar ölçün.")
    return cevaplar


def excel_etiketi(deger):
    """Türkçe Excel, Doğru ve Yanlış seçimlerini mantıksal değer olarak kaydedebilir."""
    if type(deger) is bool:
        return "Doğru" if deger else "Yanlış"
    if deger is None:
        return None
    if isinstance(deger, str):
        anahtar = deger.strip().replace("İ", "i").replace("ı", "i").casefold()
        for ad in PUAN:
            if ad.replace("ı", "i").casefold() == anahtar:
                return ad
    raise ValueError("Geçersiz etiket")


def form_oku(dosya, cevaplar):
    """Sıralanmış satırları numarayla eşleştir, başka koşunun formunu reddet."""
    wb = load_workbook(dosya, read_only=True, data_only=False)
    kayitlar = {}
    try:
        if "Kararlar" not in wb.sheetnames:
            raise ValueError("Kararlar sayfası bulunamadı.")
        for cells in wb["Kararlar"].iter_rows(min_row=6, min_col=2, max_col=8):
            no, soru, cevap, _, kaynaklar, etiket, gerekce = [x.value for x in cells]
            if all(x.value is None for x in cells):
                continue
            if type(no) is not int or not 1 <= no <= 30 or no in kayitlar:
                raise ValueError("Soru numarası eksik, geçersiz veya tekrarlı.")
            asil = cevaplar[no - 1]
            kaynak = "\n".join(f"• {k['baslik']}, s. {k['sayfa']}" for k in asil["kaynaklar"])
            if kaynak:
                uyumlu = kaynaklar == kaynak
            elif asil["aramaYontemi"] == "yok":
                uyumlu = kaynaklar in ("Kaynak yok. Yerel kapsam uyarısı.", "Yerel kapsam uyarısı.")
            else:
                uyumlu = kaynaklar == "Yeterli kanıt bulunamadı."
            if soru != asil["soru"] or cevap != asil["cevap"] or not uyumlu:
                raise ValueError(f"{no}. soru, yanıt veya kaynak seçili koşuyla uyuşmuyor.")
            if any(x.data_type in ("f", "e") for x in cells[-2:]):
                raise ValueError(f"{no}. satırda etiket ve gerekçe düz metin olmalı.")
            try:
                etiket = excel_etiketi(etiket)
            except ValueError:
                raise ValueError(f"{no}. sorudaki etiket geçersiz.") from None
            kayitlar[no] = {"no": no, "etiket": etiket,
                            "gerekce": gerekce.strip() if isinstance(gerekce, str) else ""}
    finally:
        wb.close()
    if len(kayitlar) != 30:
        raise ValueError("Her form 30 farklı soru içermeli.")
    return [kayitlar[i] for i in range(1, 31)]


def formlar(dizin, rows):
    cevaplar = yanitlari_oku(dizin, rows)
    return [form_oku(dizin / f"Degerlendirici-{i}.xlsx", cevaplar) for i in (1, 2)]


def karsilastir(kararlar):
    eksik = [[k["no"] for k in form if not k["etiket"] or not k["gerekce"]]
             for form in kararlar]
    durum = {f"Form {i} tamamlanan": 30 - len(n) for i, n in enumerate(eksik, 1)}
    if any(eksik):
        return {**durum, "durum": "İki form da tamamlanmadan karşılaştırma yapılmaz.",
                "eksik sorular": eksik}
    fark = [{"no": a["no"], "bir": a, "iki": b} for a, b in zip(*kararlar)
            if a["etiket"] != b["etiket"]]
    return {**durum, "ilk uyum %": 100 * (30 - len(fark)) / 30, "anlaşmazlıklar": fark}


def rapor(dizin, rows, excel=False):
    kaynak = {}
    if excel:
        kaynak = dict(zip(("bir", "iki"), formlar(dizin, rows)))
    else:
        yanitlari_oku(dizin, rows)

    def etiketler(ad):
        data = kaynak[ad] if ad in kaynak else json.loads(
            (dizin / f"{ad}.json").read_text(encoding="utf8"))
        if (len(data) != 30 or any(x["no"] != i or x["etiket"] not in PUAN or
                not x["gerekce"].strip() for i, x in enumerate(data, 1))):
            raise ValueError(f"{ad}: 30 insan etiketi ve gerekçesi gerekli.")
        return [x["etiket"] for x in data]
    a, b, son = map(etiketler, ("bir", "iki", "nihai"))
    say = Counter(son)
    return {**{k: say[k] for k in PUAN}, "önerilen puan": sum(PUAN[x] for x in son),
            "tam doğruluk %": 100 * say["Doğru"] / 30,
            "kaynaklı doğruluk %": 100 * son[:25].count("Doğru") / 25,
            "bilgi yokluğu %": 100 * son[25:].count("Doğru") / 5,
            "uydurma %": 100 * say["Uydurma"] / 30,
            "ilk uyum %": 100 * sum(x == y for x, y in zip(a, b)) / 30}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    grup = parser.add_mutually_exclusive_group()
    grup.add_argument("--canli", type=Path)
    grup.add_argument("--rapor", type=Path)
    grup.add_argument("--karsilastir", type=Path, help="İki bağımsız Excel formunu karşılaştır")
    parser.add_argument("--excel", action="store_true", help="İlk kararları Excel dosyalarından oku")
    args = parser.parse_args()
    if args.excel and not args.rapor:
        parser.error("--excel yalnız --rapor ile kullanılır.")
    rows = sorular()
    if args.canli:
        calistir(args.canli, rows)
    elif args.rapor or args.karsilastir:
        try:
            sonuc = (rapor(args.rapor, rows, args.excel) if args.rapor
                     else karsilastir(formlar(args.karsilastir, rows)))
        except (ValueError, OSError) as hata:
            parser.error(str(hata))
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    else:
        print("30 soru doğrulandı. Canlı çağrı ve puanlama yapılmadı.")
