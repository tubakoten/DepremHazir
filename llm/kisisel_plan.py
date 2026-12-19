"""#14: AFAD parçalarını topluca değerlendir, profil eşlemesini yerelde yap."""
import json
import os
import re
from threading import Lock

import requests
from rag import search as rag

# Anahtar, AFAD metnindeki zorunlu kanıt ve izinli kısa ifadeler.
# Model kaynak, sayfa, ilaç adı, doz ya da serbest öneri yazamaz.
KONULAR = {
    "su": ("Her bir aile üyesi düşünülerek yeterli içme",
           "Her aile üyesi için yeterli içme suyu hazırlayın.",
           "Çantaya su koyarken evdeki herkesi hesaba katın."),
    "malzeme": ("Pilli radyo, el feneri ve yedek piller",
                 "Çantaya pilli radyo, el feneri ve yedek pil koyun.",
                 "El fenerini, pilli radyoyu ve yedek pilleri çantanıza ekleyin."),
    "raf": ("alt raflara ağır, üst raflara daha hafif",
            "Ağır eşyaları alt raflara, hafifleri üst raflara yerleştirin.",
            "Rafları düzenlerken ağır eşyaları alta, hafifleri üste koyun."),
    "tesisat": ("Hasarlı elektrik kablolarının ve gaz sızıntısı",
                "Hasarlı elektrik kablolarının onarımını yaptırın.",
                "Hasarlı elektrik kabloları varsa tamir ettirin."),
    "irtibat": ("Bölge dışından ailenize ve arkadaşlarınıza bilgi",
                "Bölge dışından yakınlarınıza haber iletecek bir kişi seçin.",
                "Yakınlarınıza bilgi aktarabilecek bir bölge dışı bağlantı kişisi belirleyin."),
    "bulusma": ("Deprem sonrası buluşma yerinizi belirleyin",
                "Depremden sonra nerede buluşacağınızı belirleyin.",
                "Deprem sonrası için bir buluşma yeri seçin."),
    "destek": ("Bu kişi akraba, arkadaş ve komşunuz olabilir",
               "Şehir içinde destek alabileceğiniz bir yakınınızı belirleyin.",
               "Acil durumda destek isteyebileceğiniz bir komşu veya arkadaş seçin."),
    "has_infant": ("bebekler, yaşlılar, engelliler",
                   "Bebeğinizin özel ihtiyaçlarına uygun malzemeleri afet çantasına ekleyin.",
                   "Çantayı hazırlarken bebeğiniz için gereken malzemeleri de ayırın."),
    "has_child": ("Çocuklar için oyuncak, renkli kalem",
                  "Çocuğunuz için çantaya onu rahatlatacak bir oyuncak koyun.",
                  "Çantaya çocuğunuza güven verecek bir oyuncak ekleyin."),
    "has_elderly": ("Ailenizde yaşlı, engelli, çocuk varsa",
                    "Yaşlı yakınınıza ulaşamazsanız onu kontrol edecek bir destek kişisi seçin.",
                    "Yaşlı yakınınıza ulaşamadığınızda onu kontrol etmesini şehir içindeki destek kişinizden isteyin."),
    "takes_medication": ("İlaçlarınız, kullanım listesi",
                         "Çantanız için kullandığınız ilaçların listesini hazırlayın.",
                         "Afet çantanıza ilaç kullanım listenizi ekleyin."),
    "special_diet": ("özel diyet ve tekerlekli sandalye gibi ihtiyaçlarını belirleyin",
                     "Özel beslenme gereksinimlerini önceden belirleyin.",
                     "Hazırlık sırasında özel diyet ihtiyaçlarını belirleyin."),
    "mobility_impaired": ("tekerlekli sandalye gibi ihtiyaçlarını belirleyin",
                          "Hareket desteği için gereken araçları önceden belirleyin.",
                          "Tekerlekli sandalye gibi hareket desteği ihtiyaçlarını belirleyin."),
    "sensory_impaired": ("yedek işitme cihazı ve pili",
                         "İşitme cihazı kullanıyorsanız yedek cihaz ve pil ihtiyacını değerlendirin.",
                         "Görme desteği için baston kullanıyorsanız çanta hazırlığında bunu dikkate alın."),
    "power_or_treatment_dependent": ("cihaz ya da gereç kullanıyorsa",
                                     "Cihaz kullanıyorsanız nasıl kullanılacağını açıklayan bir not hazırlayın.",
                                     "Kullandığınız bir cihaz varsa kullanım talimatını yazılı olarak hazırlayın."),
    "pets": ("Evcil hayvan gıdası, hayvan taşıma",
             "Evcil hayvanınız için mama ve taşıma kutusu hazırlayın.",
             "Evcil hayvanınızın mamasını ve taşıma çantasını hazırlayın."),
    "ozel": ("onların özel malzemelerini koymayı",
             "Çantanıza özel ihtiyaçlarınız için gereken malzemeleri ekleyin.",
             "Özel ihtiyaçlarınız için gereken malzemeleri çantanıza koyun."),
    "kat": ("Merdiven ve asansörleri kullanmayın",
            "Sarsıntı sırasında merdiven ve asansörlerden uzak durun.",
            "Sarsıntı sürerken merdiven veya asansör kullanmayın."),
}


def kanitlar():
    sonuc = {}
    for konu, (alinti, *secenekler) in KONULAR.items():
        for p in rag.search(alinti, k=8, backend="bm25"):
            if p["kurum"] == "AFAD" and alinti in p["metin"]:
                sonuc[konu] = (p, secenekler)
                break
    return sonuc


def sec(kaynak, anahtar, model):
    # İçerik, seçili mahalle ve haneden tamamen bağımsızdır.
    veri = {k: {"parca": p["metin"], "adaylar": s} for k, (p, s) in kaynak.items()}
    sema = {"type": "OBJECT", "required": list(veri), "properties": {
        k: {"type": "STRING", "enum": ["0", "1", "yok"]} for k in veri}}
    kural = ("AFAD hazırlık planı için her konuya yalnız kendi parçasına dayanan en açık "
             "ve uygulanabilir maddeyi seç. İlk aday 0, ikinci 1. Kanıt yoksa veya ikisi de "
             "tıbbi tavsiye içeriyorsa yok döndür. Bilgi ekleme.")
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": anahtar}, timeout=(2, 7), allow_redirects=False,
        json={"systemInstruction": {"parts": [{"text": kural}]},
              "contents": [{"parts": [{"text": json.dumps(veri, ensure_ascii=False)}]}],
              "generationConfig": {"temperature": 0, "responseMimeType": "application/json",
                                   "responseSchema": sema}})
    if r.status_code != 200:
        return {}
    aday = r.json()["candidates"][0]
    if aday["finishReason"] != "STOP":
        return {}
    data = json.loads(aday["content"]["parts"][-1]["text"])
    if not isinstance(data, dict) or data.keys() != veri.keys():
        return {}
    return {k: int(v) for k, v in data.items() if v in ("0", "1")}


_kilit = Lock()
_onbellek = {}


def katalog():
    model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite").strip()
    anahtar = os.getenv("GEMINI_API_KEY")
    with _kilit:
        if model in _onbellek and anahtar:
            return _onbellek[model]
        kaynak = kanitlar()
        secimler = {}
        if anahtar and re.fullmatch(r"gemini-[a-zA-Z0-9.-]+", model):
            try:
                secimler = sec(kaynak, anahtar, model)
            except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
                pass
        if secimler:
            _onbellek[model] = kaynak, secimler
        return kaynak, secimler


def olustur(profil, risk):
    kaynak, secimler = katalog()
    ozel = [k for k in KONULAR if getattr(profil, k, None)]
    if profil.pregnant or profil.other_special_needs:
        ozel.append("ozel")
    if profil.household_size == 1 or not ozel:
        ozel.append("destek")
    ev = ["raf", "tesisat"]
    if profil.floor is not None and profil.floor != 0:
        ev.append("kat")
    iletisim = ["irtibat", "bulusma"]
    if profil.has_occasional_members or (profil.household_size or 0) > 1:
        iletisim.reverse()
    sinif = risk.riskSinifi if risk else None
    gruplar = [("Afet çantası", ["su", "malzeme"]), ("Ev içi güvenlik", ev),
               ("Aile iletişim planı", iletisim), ("Kişiye özel ihtiyaçlar", ozel)]
    if sinif in (4, 5):
        gruplar[0], gruplar[1] = gruplar[1], gruplar[0]
    bolumler = []
    kullanilan = []
    for baslik, konular in gruplar:
        maddeler = []
        for konu in konular:
            if konu not in kaynak:
                raise ValueError("Kanıt bulunamadı")
            p, adaylar = kaynak[konu]
            # Yalnız kanıtla eşleştirilmiş editoryal ifadeler gösterilir.
            kullanilan.append(konu in secimler)
            maddeler.append(dict(metin=adaylar[secimler.get(konu, 0)], kaynakId=p["id"],
                                 belge=p["belge"], sayfa=p["sayfa"]))
        bolumler.append(dict(baslik=baslik, maddeler=maddeler))
    yontem = "gemini" if all(kullanilan) else "karma" if any(kullanilan) else "yerel"
    return dict(bolumler=bolumler, riskSinifi=sinif, yontem=yontem)
