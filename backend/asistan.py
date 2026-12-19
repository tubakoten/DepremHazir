"""Issue #13. Dış servislere ham soru ve profil yerine genel konu terimleri gider."""
import re

import kaynaklar
from llm import asistan_gemini as gemini

UYARI = "Bu konuda AFAD kaynaklarımızda bilgi bulamadım. Acil durumda 112'yi arayın."

# Serbest metin, kişi adları, adresler ve sağlık öyküsü dışarı aktarılmaz.
# Yalnız sabit sözlükteki afet terimleri kullanılır, ekler yerelde kalır.
KONULAR = """
deprem afet sarsıntı artçı enkaz sel yangın tsunami öncesi önce sonra sırasında anında
hazırlık hazır plan tatbikat prova hareket aile evde evim okul işyeri bina apartman
kiraya belge rapor sağlam risk güvenli mahalle istanbul fay hat büyüklü beklenen yarın
olacak geçiyor görebilir en kaç kat hasarlı gir çık koş kapı asansör merdiven
pencere balkon cam yatak masa alt üst altında yan duvar kolon çök kapan tutun
kaçış tahliye dışarı sokak araç araba otobüs metro tren in dur deniz açık alan
toplanma buluşma yol ulaş öğren bul git önceden özellik önemli yakın yardım ses duyur
düdük telefon acil iletişim haber elektrik gaz doğalgaz su vana yangın söndür
çanta malzeme koy ekle hazırla sakla tut gerekli yiyecek gıda içecek miktar
pil fener radyo battaniye kıyafet hijyen ilk ilaç bebek çocuk yaşlı evcil hayvan
karne özel ihtiyaç erişilebilir engelli işitme cihaz görme tekerlekli sandalye
not kişi eşya mobilya dolap televizyon kitap raf ağır sabitle nokta böcek sprey
ne neler neyi nasıl neden nerede nereye nerden nereden hangi neyle zaman yap
bin kullan kal bırak korun doğru yanlış öner yasak gerekir gerekli mi mı mu mü
çıkış park köprü tünel araç sür durdur duvar baca soba çatı mutfak banyo
depola stok kaçın sabitlen gaz kes vanayı kapat sıkış kurtarma yıkıl hasar
altına üstüne uzak yakın yaklaş düş önlem yönetmelik dayanıklı zemin beton
açık güvenlik kontrol süre gün saat litre miktar düzenli yenile değiştir
tahmin kesin tarih neresi kaçta olacak yarın büyüklük zaman fay hattı
görme işitme erişim yedek pil yardım beslenme bakım su dayanıklı
emin değil şüphe kuşku belirsiz bilmiyor yok hayır var olunca varken
sağlamlık dayanıklılık ölçüm denetim inceleme test uygunluk güvenilir
sağlık karne fotokopi asıl kopya orijinal malzeme liste içerik donanım
kimlik pasaport ruhsat evrak ekipman protez
büyük küçük hafif gereç seç seçim kriter özellik erişim kolaylık
planla düşün hangi mümkün gerekir zorunlu sakın sadece olmadan
""".split()
ESLEME = {"bebe": "bebek", "çant": "çanta", "sabit": "sabitle", "büyüklü": "büyüklük",
          "ogren": "öğren", "kapi": "kapı", "canta": "çanta", "ogr": "öğren",
          "alan": "alan", "yiyece": "yiyecek", "sağlamlığ": "sağlamlık", "dayanıklılığ": "dayanıklılık",
          "gerec": "gereç", "değil": "değil", "buluş": "buluşma", "bulus": "buluşma",
          "çocuğ": "çocuk", "cocug": "çocuk"}


SOZLUK = sorted(set(KONULAR).union(ESLEME), key=len, reverse=True)


# Yalnız izinli fiiller ve sabit ekler aktarılır. Örneğin “binmeliyim”
# gereklilik, “binmemeliyim” olumsuz gerekliliktir.
FIIL = re.compile(
    r"(yap|in|bin|gir|çık|koş|kal|koy|al|git|kullan|bekle|tut|ekle|aç|kapat|taşı|ara)"
    r"(ma|me|malı|meli|malıyım|meliyim|malıyız|meliyiz|mamalıyım|memeliyim|"
    r"mamalıyız|memeliyiz|mayın|meyin|abilirim|ebilirim|abilir|ebilir|"
    r"ayım|eyim|iyim|yim|ayız|eyiz|alım|elim|mak|mek|madan|meden)?"
)


def konu(soru, profil):
    kelimeler = re.findall("[a-zçğıöşü]+", soru.replace("İ", "i").lower())
    terimler = []
    for kelime in kelimeler:
        fiil = FIIL.fullmatch(kelime)
        if fiil:
            terimler.append(fiil.group())
            continue
        eslesen = next((k for k in SOZLUK if kelime == k or
                        (len(k) >= 3 and kelime.startswith(k))), "")
        if eslesen:
            terimler.append(ESLEME.get(eslesen, eslesen))
    return " ".join(terimler)


def profil_ekleri(terimler, profil):
    """Çanta sorularında hanenin genel ihtiyaç adları (sağlık ayrıntısı yok).

    Bunlar soruya karıştırılmaz: karıştırılınca "çantaya ne koymalıyım?" sorusu
    "evcil hayvan için çantaya ne koymalıyım?" gibi anlaşılıyor ve genel liste
    kayboluyordu. Gemini'ye ayrı alan olarak gider.
    """
    if not profil or "çanta" not in terimler:
        return []
    return [ad for var, ad in [(profil.has_infant, "bebek"), (profil.has_child, "çocuk"),
                               (profil.pets, "evcil hayvan")] if var and ad not in terimler]


def liste_devami(adaylar, konular):
    """Yarım kalan bir listeyi aynı sayfadan tamamla. En fazla dört parça kullan."""
    ilk = adaylar[:4]
    if len(ilk) < 4 or not konular.intersection({"malzeme", "liste", "içerik", "çanta", "gereç"}):
        return ilk
    parcalar = kaynaklar.rag.load_chunks()
    for p in ilk[:3]:
        metin = p["metin"].rstrip()
        if not metin or metin.endswith((".", "!", "?")):
            continue
        for once, sonra in zip(parcalar, parcalar[1:]):
            if once["id"] != p["id"] or sonra["kurum"] != "AFAD":
                continue
            if (once["dosya"], once["sayfa"]) != (sonra["dosya"], sonra["sayfa"]):
                continue
            if any(k["id"] == sonra["id"] for k in ilk):
                continue
            # Yalnız sonraki parça aynı metnin sonunu tekrar ediyorsa bağla.
            if any(sonra["metin"].startswith(metin[-n:]) for n in range(30, min(300, len(metin)) + 1)):
                return ilk[:3] + [sonra]
    return ilk


def bolumler(metin):
    """Bölümler özgün metnin kesintisiz dilimleridir. Kısa başlıkları ayırma."""
    bas = 0
    sonuc = {}
    for sinir in re.finditer(r"(?<=[.!?])\s+", metin):
        son = sinir.end()
        if son - bas >= 100 and len(metin) - son >= 80:
            sonuc[str(len(sonuc) + 1)] = metin[bas:son]
            bas = son
    sonuc[str(len(sonuc) + 1)] = metin[bas:]
    return sonuc


def kontrol(sonuc, parcalar, sorgu):
    if not isinstance(sonuc, dict):
        raise gemini.ServisHatasi()
    cevap, atiflar = sonuc.get("cevap"), sonuc.get("atiflar")
    if not isinstance(cevap, str) or not isinstance(atiflar, list):
        raise gemini.ServisHatasi()
    if not cevap.strip() and not atiflar:
        return None
    if not cevap.strip() or not atiflar or len(cevap) > 1800 or "://" in cevap:
        raise gemini.ServisHatasi()
    kaynak, kanit = {}, []
    for a in atiflar:
        if not isinstance(a, dict) or not isinstance(a.get("id"), str):
            raise gemini.ServisHatasi()
        p = parcalar.get(a["id"])
        secim = a.get("bolumler")
        if (not p or set(a) != {"id", "belge", "sayfa", "bolumler"}
                or a["belge"] != p["belge"] or type(a["sayfa"]) is not int
                or a["sayfa"] != p["sayfa"] or not isinstance(secim, list) or not secim):
            raise gemini.ServisHatasi()
        bolum = bolumler(p["metin"])
        if any(type(i) is not int or str(i) not in bolum for i in secim):
            raise gemini.ServisHatasi()
        for i in sorted(set(secim)):
            alinti = bolum[str(i)]
            if len(alinti.strip()) < 10 or alinti not in p["metin"]:
                raise gemini.ServisHatasi()
            kanit.append({"alinti": alinti, "baglam": p["metin"]})
        kaynak[p["id"]] = dict(id=p["id"], baslik=p["belge"], kurum="AFAD",
                               sayfa=p["sayfa"], url=p["url"])
    if gemini.destekli_mi(sorgu, cevap, kanit):
        return cevap.strip(), list(kaynak.values())
    return None


# Gizlilik filtresinden yalnız "en" gibi genel sözcükler kalırsa
# model eksik sorunun konusunu AFAD parçalarından tahmin etmemeli.
AFET_KONULARI = frozenset("""
deprem afet sarsıntı artçı enkaz sel yangın tsunami tatbikat tahliye kaçış
hazırlık çanta toplanma buluşma acil yardım kurtarma sıkış çök kapan tutun
bina apartman hasarlı hasar dayanıklılık sağlamlık fay zemin kolon yönetmelik
asansör merdiven metro otobüs tren araç balkon kapı pencere yatak
mobilya sabitle sabitlen dolap televizyon raf eşya kitap sprey
gaz doğalgaz vana elektrik söndür soba baca
düdük fener radyo pil battaniye hijyen ilaç gıda yiyecek içecek su stok
engelli işitme tekerlekli protez evcil karne iletişim
""".split())


def sor(istek):
    sorgu = konu(istek.soru, None)
    ekler = profil_ekleri(sorgu.split(), istek.profil)
    yok = dict(cevap=UYARI, kaynaklar=[], kaynaktaVar=False, aramaYontemi="yok")
    # AFAD hazırlık belgelerinden kişisel bina ve gelecek tahmini çıkarılamaz.
    konular = set(sorgu.split())
    tahmin = "deprem" in konular and konular.intersection({"yarın", "olacak", "tahmin", "kaçta"})
    yerel_analiz = konular.intersection({"mahalle", "fay", "zemin"}) and konular.intersection(
        {"risk", "güvenli", "geçiyor", "yakın", "en"})
    bina_raporu = "bina" in konular and "rapor" in konular and "risk" in konular
    if AFET_KONULARI.isdisjoint(konular) or tahmin or yerel_analiz or bina_raporu:
        return yok
    gemini.ayarlar()
    arama = kaynaklar.ara(sorgu, k=4)
    yok["aramaYontemi"] = arama["aramaYontemi"]
    adaylar = arama["parcalar"]
    if any(p["ekipNotu"] for p in adaylar):
        # Korpusta tek ekip notu var. Onun yerine bir sonraki AFAD parçasını al.
        arama = kaynaklar.ara(sorgu, k=5)
        adaylar = arama["parcalar"]
        yok["aramaYontemi"] = arama["aramaYontemi"]
    afad = [p for p in adaylar if p["kurum"] == "AFAD" and not p["ekipNotu"]]
    if ekler and afad:
        # Genel sorunun parçaları önce gelir; hanenin ihtiyacı için en iyi
        # yeni parça yalnız son sıranın yerine girer (toplam 4 parça kalır).
        ek = kaynaklar.ara(sorgu + " " + " ".join(ekler), k=4)["parcalar"]
        var = {p["id"] for p in afad}
        yeni = next((p for p in ek if p["kurum"] == "AFAD" and not p["ekipNotu"]
                     and p["id"] not in var), None)
        if yeni:
            afad = afad[:3] + [yeni]
    parcalar = {p["id"]: p for p in liste_devami(afad, konular)}
    if not parcalar:
        return yok
    veri = {"soru": sorgu, "ek_ihtiyaclar": ekler, "parcalar": [
        dict(id=p["id"], belge=p["belge"], sayfa=p["sayfa"], bolumler=bolumler(p["metin"]))
        for p in parcalar.values()]}
    denetim = sorgu + (f" (hane için ayrıca: {', '.join(ekler)})" if ekler else "")
    sonuc = kontrol(gemini.yanitla(veri), parcalar, denetim)
    if not sonuc:
        return yok
    return dict(cevap=sonuc[0], kaynaklar=sonuc[1], kaynaktaVar=True,
                aramaYontemi=arama["aramaYontemi"])
