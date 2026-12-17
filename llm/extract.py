"""
DepremHazır İstanbul — Hane ihtiyaç profili çıkarma (Ollama)

Yöntemler:
    prompt    : LLM 14 alanlı profili doğrudan üretir (başlangıç ölçümü, 29 Kasım).
    hybrid    : (= hibrit v3, donduruldu, varsayılan) LLM kişileri listeler + ihtiyaçları işaretler; kişi sayısı ve
                bebek/çocuk/yaşlı/ara sıra alanlarını kod hesaplar.
    hybrid_v4 : hybrid + pets/floor/special_diet için metne bakan kod kuralları (#25). Prompt ve LLM çağrısı v3 ile
                AYNI; yalnızca LLM çıktısından sonra çalışır. Yeni ayrılmış setle doğrulanınca varsayılan olacak.
Hepsinin son çıktısı household_profile.schema.json'a uyar.

Kullanım:
    python extract.py "Eşim, ben ve 2 yaşındaki kızımla 5. katta oturuyoruz"
    python extract.py --mode prompt "metin"
    python extract.py --model llama3.2:3b "metin"
    echo "metin" | python extract.py

Gerekenler:
    ollama pull qwen2.5:3b
    pip install requests jsonschema
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import requests
from jsonschema import Draft202012Validator

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
DEFAULT_MODEL = "qwen2.5:3b"
DEFAULT_MODE = "hybrid"
MODES = ("prompt", "hybrid", "hybrid_v4")
HYBRID_MODES = ("hybrid", "hybrid_v4")

HERE = Path(__file__).parent
SCHEMA = json.loads((HERE / "household_profile.schema.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA)
FIELDS = list(SCHEMA["properties"].keys())

LLM_SCHEMA = json.loads((HERE / "llm_output.schema.json").read_text(encoding="utf-8"))
LLM_VALIDATOR = Draft202012Validator(LLM_SCHEMA)

# LLM'in iki yöntemde de doğrudan doldurduğu ihtiyaç alanları
NEED_FIELDS = [
    "pregnant", "mobility_impaired", "sensory_impaired", "other_special_needs",
    "takes_medication", "power_or_treatment_dependent", "special_diet", "pets", "floor",
]

# ---------------------------------------------------------------------------
# Yöntem 1: sadece prompt (başlangıç ölçümündeki hali, DEĞİŞTİRMEYİN)
# ---------------------------------------------------------------------------

PROMPT_ONLY_SYSTEM_PROMPT = """Sen bir deprem hazırlık uygulaması için bilgi çıkarıcısın.
Kullanıcı hanesini Türkçe anlatır. Sen YALNIZCA metinde açıkça yazan bilgileri JSON olarak çıkarırsın.

GENEL KURALLAR
- Emin değilsen null yaz. Yaş tahmin etme, hastalık tanısı koyma, kişi sayısı uydurma.
- Yazım hatalarını anlamına göre oku ("kaliyorum" = kalıyorum, "yasinda" = yaşında).
- false yalnızca metin bunu açıkça söylüyorsa ya da evdeki herkes bilinip hiçbiri o duruma uymuyorsa yazılır.
- Yaş grubu ve ihtiyaç alanları evde sürekli yaşayanları VE ara sıra kalanları kapsar.

ALANLAR
household_size: Evde SÜREKLİ yaşayan kişi sayısı. Anlatan kişi evde yaşıyorsa dahil.
  Ara sıra kalanlar ve başka evde yaşayanlar dahil değil. Anlatan kişi başka evde yaşıyorsa onu sayma.
  "Sanırım", "galiba", "kalabalık" gibi kesin olmayan ifadelerde null.
has_infant: 0-2 yaş (2 dahil) ya da "bebek" denen biri varsa true.
has_child: 3-17 yaş ya da "çocuk/çocuklar" denen biri varsa true.
has_elderly: 65 yaş ve üstü ya da "yaşlı", "dede", "nine", "babaanne", "anneanne" denen biri varsa true.
  Yaşı verilmeyen anne, baba, kayınvalide, eş için null.
  Yaş grupları için false: evdeki herkesin kim olduğu biliniyor ve hiçbiri o gruba girmiyor.
  Yaşı belirsiz kardeş, oğul veya kız varsa has_infant ve has_child null olur.
has_occasional_members: Ara sıra kalan, gelip giden biri varsa true. Değinilmemişse null.
pregnant: Hamile biri varsa true.
mobility_impaired: Yürüme güçlüğü, yürümek için baston, yürüteç, tekerlekli sandalye, merdiven çıkamama,
  yatağa bağlılık. Görme engelli kişinin bastonu bu alana girmez.
sensory_impaired: İşitme cihazı, işitme kaybı, işaret dili, görme engeli, iyi görememe.
other_special_needs: Kullanıcı özel gereksinim, gelişimsel fark ya da ses/kalabalık gibi şeylerle zorlanma
  belirtmişse true. Tanı yazma.
takes_medication: İlaç, insülin, sprey kullanan biri varsa true (düzenli ya da ara sıra).
  "İlaç kullanmıyorum" / "kimse ilaç kullanmıyor" -> false.
  Sadece hastalık adı geçip ilaç söylenmemişse ("astımı var") null.
power_or_treatment_dependent: Oksijen cihazı, solunum cihazı, diyaliz gibi elektriğe ya da tedavi merkezine
  bağımlı biri varsa true. İnsülin ve diğer ilaçlar bu alana değil takes_medication alanına girer.
special_diet: Gıda alerjisi, çölyak/glutensiz, özel mama, özel beslenme varsa true.
  Normal bebek maması ve evcil hayvanın maması sayılmaz.
pets: kedi -> "cat", köpek -> "dog", kuş -> "bird", balık -> "fish", diğer -> "other".
  Hiç değinilmemişse null. "Evcil hayvanımız yok" -> []. "Köpek yok, kedimiz var" -> ["cat"].
floor: Oturulan kat. Zemin/giriş = 0, bodrum = -1. "2+1" oda sayısıdır, kat değildir.
"""

# Üç örnek (profil formatında). Bu metinler test setinde OLMAMALI.
PROMPT_ONLY_FEW_SHOT = [
    (
        "Ben, eşim, 3 yaşındaki oğlumuz ve 68 yaşındaki kayınpederim birlikte yaşıyoruz. "
        "Kayınpederim yürüteçle yürüyor ve her gün tansiyon ilacı içiyor. 4. kattayız, evcil hayvanımız yok.",
        {
            "household_size": 4, "has_infant": False, "has_child": True, "has_elderly": True,
            "has_occasional_members": None, "pregnant": None, "mobility_impaired": True,
            "sensory_impaired": None, "other_special_needs": None, "takes_medication": True,
            "power_or_treatment_dependent": None, "special_diet": None, "pets": [], "floor": 4,
        },
    ),
    (
        "Kız arkadaşımla yaşıyorum. Hafta sonları 9 yaşındaki yeğenim de bize geliyor. "
        "Kız arkadaşım laktoz yüzünden süt ürünleri yiyemiyor. Bir kedimiz var.",
        {
            "household_size": 2, "has_infant": False, "has_child": True, "has_elderly": None,
            "has_occasional_members": True, "pregnant": None, "mobility_impaired": None,
            "sensory_impaired": None, "other_special_needs": None, "takes_medication": None,
            "power_or_treatment_dependent": None, "special_diet": True, "pets": ["cat"], "floor": None,
        },
    ),
    (
        "galiba 5-6 kişi oluyoruz kuzenler gelip gidiyor. babam evde solunum cihazına bağlı, "
        "annem hiç ilaç kullanmıyor. zemin kattayız",
        {
            "household_size": None, "has_infant": None, "has_child": None, "has_elderly": None,
            "has_occasional_members": True, "pregnant": None, "mobility_impaired": None,
            "sensory_impaired": None, "other_special_needs": None, "takes_medication": None,
            "power_or_treatment_dependent": True, "special_diet": None, "pets": None, "floor": 0,
        },
    ),
]


# ---------------------------------------------------------------------------
# Yöntem 2: hibrit (LLM + kod)
# ---------------------------------------------------------------------------

HYBRID_SYSTEM_PROMPT = """Sen bir deprem hazırlık uygulaması için bilgi çıkarıcısın.
Kullanıcı hanesini Türkçe anlatır. Sen YALNIZCA metinde açıkça yazan bilgileri JSON olarak çıkarırsın.

GENEL KURALLAR
- Emin değilsen null yaz. Yaş tahmin etme, hastalık tanısı koyma.
- Yazım hatalarını anlamına göre oku ("kaliyorum" = kalıyorum, "yasinda" = yaşında).
- false yalnızca metin bunu açıkça söylüyorsa yazılır ("ilaç kullanmıyorum", "evcil hayvanımız yok").

members: Metinde geçen HER kişiyi ayrı yaz.
  - Anlatan kişi evde yaşıyorsa {"relation": "ben"} olarak ekle ("eşimle yaşıyorum" -> ben + eş).
  - Çoğulları tek tek yaz: "ikizlerimiz" -> 2 kişi, "iki ev arkadaşım" -> 2 kişi, "üç çocuk (3, 9, 14)" -> 3 kişi.
  - Sadece metinde geçen kişileri yaz. Kişi uydurma; evcil hayvanlar kişi değildir.
  - "Kız kardeşim" / "erkek kardeşim" / "abla" / "ağabey" -> kardeş. "Kızım" -> kız, "oğlum" -> oğul.
  - relation: ben, eş, anne, baba, kardeş, oğul, kız, çocuk, bebek, dede, nine, kayınvalide, kayınpeder,
    ev arkadaşı, yetişkin, yaşlı, akraba, diğer.
    anneanne/babaanne -> nine. sevgili/nişanlı/kız arkadaş (partner) -> eş. kuzen/yeğen/teyze -> akraba.
    "iki yetişkin" -> 2 x yetişkin. "yaşlı biri" -> yaşlı.
  - age: metinde yazan yaş. "X aylık" -> 0. Yaş yazmıyorsa null. Yaşı asla tahmin etme.
  - lives: evde sürekli yaşıyorsa "sürekli"; ara sıra kalıyor/gelip gidiyorsa "ara sıra";
    başka evde yaşıyorsa "başka evde" (ör. anlatan kişi yakın sokakta oturuyorsa ben -> "başka evde";
    komşunun çocuğu -> "başka evde").

İHTİYAÇ ALANLARI (evde sürekli yaşayan veya ara sıra kalan herkes için):
pregnant: hamile biri varsa true.
mobility_impaired: yürüme güçlüğü, yürümek için baston, yürüteç, tekerlekli sandalye, merdiven çıkamama.
  Görme engelli kişinin bastonu bu alana GİRMEZ.
sensory_impaired: işitme cihazı, işitme kaybı, işaret dili, görme engeli, iyi görememe.
other_special_needs: özel gereksinim, gelişimsel fark, ses veya kalabalıkla zorlanma. Tanı yazma.
takes_medication: ilaç, insülin veya sprey kullanan biri varsa true (düzenli ya da ara sıra).
  Sadece hastalık adı geçip ilaç söylenmemişse null.
power_or_treatment_dependent: SADECE cihaz veya tedavi bağımlılığı: oksijen cihazı, solunum cihazı, diyaliz.
  İlaçlar (insülin, tansiyon ilacı, kalp ilacı, sprey) bu alana GİRMEZ -> bunlar için null bırak.
special_diet: gıda alerjisi (ör. süt, susam), çölyak/glutensiz, özel mama, özel beslenme.
  Normal bebek maması/bez ihtiyacı GİRMEZ. Evcil hayvanın maması GİRMEZ.
pets: kedi -> "cat", köpek -> "dog", kuş -> "bird", balık -> "fish", diğer -> "other".
  Değinilmemişse null. "Evcil hayvanımız yok" -> []. "Köpek yok, kedimiz var" -> ["cat"].
floor: oturulan kat. Zemin/giriş = 0, bodrum = -1. "2+1" oda sayısıdır, kat değildir.
"""

# Not (30 Kasım): Bu örneklerin yerine iki kısa örnek (teyze, yeğen, kayınbirader) denendi; model
# kişi listelemede ve ihtiyaç alanlarında geriledi (dolu alan ~%75). Örnek kopyalama sorununu kod
# (clean_members) çözdüğü için bu dört örneğe dönüldü.
# Dört örnek (hibrit çıktı formatında). Bu metinler test setinde OLMAMALI.
HYBRID_FEW_SHOT = [
    (
        "Ben, eşim, 3 yaşındaki oğlumuz ve 68 yaşındaki kayınpederim birlikte yaşıyoruz. "
        "Kayınpederim yürüteçle yürüyor ve her gün tansiyon ilacı içiyor. 4. kattayız, evcil hayvanımız yok.",
        {
            "members": [
                {"relation": "ben", "age": None, "lives": "sürekli"},
                {"relation": "eş", "age": None, "lives": "sürekli"},
                {"relation": "oğul", "age": 3, "lives": "sürekli"},
                {"relation": "kayınpeder", "age": 68, "lives": "sürekli"},
            ],
            "pregnant": None, "mobility_impaired": True, "sensory_impaired": None,
            "other_special_needs": None, "takes_medication": True,
            "power_or_treatment_dependent": None, "special_diet": None, "pets": [], "floor": 4,
        },
    ),
    (
        "Kız arkadaşımla yaşıyorum. Hafta sonları 9 yaşındaki yeğenim de bize geliyor. "
        "Kız arkadaşım süt alerjisi yüzünden süt ürünleri yiyemiyor. Bir kedimiz var.",
        {
            "members": [
                {"relation": "ben", "age": None, "lives": "sürekli"},
                {"relation": "eş", "age": None, "lives": "sürekli"},
                {"relation": "akraba", "age": 9, "lives": "ara sıra"},
            ],
            "pregnant": None, "mobility_impaired": None, "sensory_impaired": None,
            "other_special_needs": None, "takes_medication": None,
            "power_or_treatment_dependent": None, "special_diet": True, "pets": ["cat"], "floor": None,
        },
    ),
    (
        "galiba 5-6 kişi oluyoruz kuzenler gelip gidiyor. babam evde solunum cihazına bağlı, "
        "annem hiç ilaç kullanmıyor. zemin kattayız",
        {
            "members": [
                {"relation": "ben", "age": None, "lives": "sürekli"},
                {"relation": "baba", "age": None, "lives": "sürekli"},
                {"relation": "anne", "age": None, "lives": "sürekli"},
                {"relation": "akraba", "age": None, "lives": "ara sıra"},
            ],
            "pregnant": None, "mobility_impaired": None, "sensory_impaired": None,
            "other_special_needs": None, "takes_medication": None,
            "power_or_treatment_dependent": True, "special_diet": None, "pets": None, "floor": 0,
        },
    ),
    (
        "5 kişiyiz: eşim, ben, iki kızımız (5 ve 7 yaşında) ve babaannem. Ablam da hafta sonları geliyor. "
        "Babaannem işitme cihazı takıyor.",
        {
            "members": [
                {"relation": "eş", "age": None, "lives": "sürekli"},
                {"relation": "ben", "age": None, "lives": "sürekli"},
                {"relation": "kız", "age": 5, "lives": "sürekli"},
                {"relation": "kız", "age": 7, "lives": "sürekli"},
                {"relation": "nine", "age": None, "lives": "sürekli"},
                {"relation": "kardeş", "age": None, "lives": "ara sıra"},
            ],
            "pregnant": None, "mobility_impaired": None, "sensory_impaired": True,
            "other_special_needs": None, "takes_medication": None,
            "power_or_treatment_dependent": None, "special_diet": None, "pets": None, "floor": None,
        },
    ),
]

# ---------------------------------------------------------------------------
# Kod tarafı: Begüm'ün kurallarıyla yaş grubu ve kişi sayısı hesaplama
# ---------------------------------------------------------------------------

# Yaşı verilmemiş kişinin hangi gruba girdiği (ilişkiden). None = bilinmiyor.
#   "infant" / "child" / "elderly" : kesin
#   "adult_or_elderly"             : bebek/çocuk değil, yaşlı olup olmadığı bilinmiyor
RELATION_CLASS = {
    "bebek": "infant",
    "çocuk": "child",
    "dede": "elderly", "nine": "elderly", "yaşlı": "elderly",
    "ben": "adult_or_elderly", "eş": "adult_or_elderly", "anne": "adult_or_elderly",
    "baba": "adult_or_elderly", "kayınvalide": "adult_or_elderly", "kayınpeder": "adult_or_elderly",
    "ev arkadaşı": "adult_or_elderly", "yetişkin": "adult_or_elderly",
    "kardeş": None, "oğul": None, "kız": None, "akraba": None, "diğer": None,
}


def age_class(member: dict):
    age = member.get("age")
    if age is not None:
        if age <= 2:
            return "infant"
        if age <= 17:
            return "child"
        if age <= 64:
            return "adult"
        return "elderly"
    return RELATION_CLASS.get(member.get("relation"))


_FOLD = str.maketrans("çğıöşü", "cgiosu")


def fold(text: str) -> str:
    """Türkçe küçük harf + aksansız ("Eşimle" -> "esimle", "KIZIM" -> "kizim"). Yazım hatalarına dayanıklı."""
    return text.replace("İ", "i").replace("I", "ı").lower().translate(_FOLD)


NUMBER_WORDS = {
    "bir": 1, "iki": 2, "üç": 3, "uc": 3, "dört": 4, "dort": 4, "beş": 5, "bes": 5, "altı": 6, "alti": 6,
    "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10,
}
# "4 kişiyiz", "Evde 5 kişi varız", "3 kisiyiz" (yazım hatası), "iki kişiyiz". "4 kişilik" ve "5-6 kişi" sayılmaz.
STATED_SIZE_RE = re.compile(
    r"(?<![\w+\-])(\d{1,2}|" + "|".join(NUMBER_WORDS) + r")\s*ki[sş]i(?!lik)", re.IGNORECASE
)
# Belirsizlik: "kalabalık" ya da "5-6 kişi" gibi aralık tek başına yeter; "sanırım/galiba/herhalde/yaklaşık" ise ancak kişi sayısıyla
# aynı cümledeyse sayılır ("3 kişiyiz sanırım" evet, "doğuma yaklaşık 2 ay kaldı" hayır). Tam kelime eşleşmesi.
CROWD_RE = re.compile(r"(?<!\w)(kalabalık|kalabalik)(?!\w)", re.IGNORECASE)
HEDGE_RE = re.compile(r"(?<!\w)(sanırım|sanirim|galiba|herhalde|yaklaşık|yaklasik)(?!\w)", re.IGNORECASE)
SENTENCE_SPLIT_RE = re.compile(r"[.!?;\n]+")
PERSON_WORD_RE = re.compile(r"ki[sş]i(?!lik)", re.IGNORECASE)
RANGE_SIZE_RE = re.compile(r"\d{1,2}\s*-\s*\d{1,2}\s*ki[sş]i", re.IGNORECASE)   # "5-6 kişi"


# Tek başına yaşama: "yalnız yaşıyorum", "yalnızım", "tek başıma", "tek yaşıyorum" (aksansız aranır).
# "Yalnız annem..." (= ama) eşleşmesin diye "yalnız" ardından fiil/ek istenir.
SOLO_RE = re.compile(
    r"(?<![a-z])(yalniz(im|\s*yas|\s*kal|\s*otur)|tek\s*(basima|basina|yas|kal|otur))"
)


def stated_size_from_text(text: str):
    """Metinde açıkça yazan kişi sayısı ("4 kişiyiz" ya da "yalnız yaşıyorum" = 1).
    Birden fazla farklı sayı varsa ("5-6 kişi") güvenme -> None."""
    if SOLO_RE.search(fold(text)) and not STATED_SIZE_RE.search(text):
        return 1
    values = set()
    for m in STATED_SIZE_RE.finditer(text):
        tok = m.group(1).lower()
        values.add(int(tok) if tok.isdigit() else NUMBER_WORDS[tok])
    return values.pop() if len(values) == 1 else None


def size_uncertain_from_text(text: str) -> bool:
    if CROWD_RE.search(text) or RANGE_SIZE_RE.search(text):
        return True
    return any(
        HEDGE_RE.search(sentence) and PERSON_WORD_RE.search(sentence)
        for sentence in SENTENCE_SPLIT_RE.split(text)
    )


# ---------------------------------------------------------------------------
# Kişi listesini metne göre temizleme (LLM kişi uydurabiliyor, "6 aylık"ı 6 yaş sanabiliyor,
# anlatan kişiyi atlayabiliyor). Hepsi metne bakan, açıklanabilir kurallar.
# ---------------------------------------------------------------------------

# Bir ilişkinin metinde geçtiğine kanıt sayılan kelime başları (aksansız). Kelime başında aranır.
# Çocuk ilişkileri ortak kanıt kullanır: model "Çocuk 5 yaşında" için "oğul" yazabilir; bu uydurma değil.
_CHILD = [r"ogl", r"ogul", r"kiz(?!\s*kardes)", r"cocug", r"cocuk", r"bebe", r"ikiz", r"evlat", r"\d+\s*ayl[i]k"]
RELATION_EVIDENCE = {
    "eş": [r"es(?!ya)", r"kari", r"koca", r"sevgili", r"nisanli", r"partner", r"ebeveyn"],
    "anne": [r"anne(?!anne)"],
    "baba": [r"baba(?!anne|nne)"],
    "kardeş": [r"kardes", r"abla", r"agabey", r"abi"],
    "oğul": _CHILD, "kız": _CHILD, "çocuk": _CHILD, "bebek": _CHILD,
    "dede": [r"dede"],
    "nine": [r"nine", r"anneanne", r"babaanne", r"babanne"],
    "kayınvalide": [r"kayinvalide", r"kaynana", r"kayin\s*anne"],
    "kayınpeder": [r"kayinpeder", r"kaynata", r"kayin\s*baba"],
    "ev arkadaşı": [r"arkadas"],
    "yetişkin": [r"yetiskin", r"ebeveyn"],
    "yaşlı": [r"yasli"],
    "akraba": [r"akraba", r"kuzen", r"yegen", r"teyze", r"hala", r"amca", r"dayi", r"eniste", r"yenge", r"torun"],
}
# "ben" ve "diğer" her zaman kabul edilir.
_EVIDENCE_RE = {
    rel: re.compile(r"(?<![a-z0-9])(?:" + "|".join(stems) + r")") for rel, stems in RELATION_EVIDENCE.items()
}

_NUM = r"(\d{1,2}|" + "|".join(fold(w) for w in NUMBER_WORDS) + r")"
MONTHS_RE = re.compile(r"(?<![a-z0-9])" + _NUM + r"\s*ayl[i]k")          # "6 aylık", "alti aylik"
YEARS_RE = re.compile(r"(?<![a-z0-9])" + _NUM + r"\s*yas")                # "6 yaşında", "6 yasinda"
# Anlatan kişi başka evde: "ben yakın sokaktayım", "ben ayrı evde oturuyorum"
SPEAKER_ELSEWHERE_RE = re.compile(
    r"(?<![a-z])ben\b[^.;]{0,25}(yakin|ayri|baska|karsi)\s*(sokak|ev|bina|daire|mahalle|apartman|sehir|semt)"
)


def _num(tok: str) -> int:
    return int(tok) if tok.isdigit() else NUMBER_WORDS[next(k for k in NUMBER_WORDS if fold(k) == tok)]


def clean_members(members: list[dict], text: str) -> tuple[list[dict], list[str]]:
    """Dönüş: (temizlenmiş kişi listesi, yapılan düzeltmelerin açıklaması)."""
    f = fold(text)
    notes = []
    months = {_num(m.group(1)) for m in MONTHS_RE.finditer(f)}
    years = {_num(m.group(1)) for m in YEARS_RE.finditer(f)}

    cleaned = []
    for m in members:
        m = dict(m)
        rel = m.get("relation")
        # Kural 2: metinde kanıtı olmayan ilişkiyi at
        if rel in _EVIDENCE_RE and not _EVIDENCE_RE[rel].search(f):
            notes.append(f"metinde geçmeyen kişi atıldı: {rel}")
            continue
        # Kural 3: "6 aylık" -> model 6 yazdıysa 0 yap (aynı sayı "6 yaşında" olarak da geçmiyorsa)
        age = m.get("age")
        if age is not None and age in months and age not in years and age != 0:
            notes.append(f"yaş düzeltildi: {rel} {age} -> 0 ({age} aylık)")
            m["age"] = 0
        cleaned.append(m)

    # Kural 4: anlatan kişi. Başka evde yaşadığı yazıyorsa "başka evde", listede yoksa ekle.
    elsewhere = bool(SPEAKER_ELSEWHERE_RE.search(f))
    speakers = [m for m in cleaned if m.get("relation") == "ben"]
    if elsewhere:
        for m in speakers:
            if m.get("lives") != "başka evde":
                notes.append("anlatan kişi başka evde olarak düzeltildi")
                m["lives"] = "başka evde"
    elif not speakers and not any(m.get("relation") == "yetişkin" for m in cleaned):
        # "2 yetişkin 1 çocuk" gibi genel sayımda anlatan kişi zaten yetişkinlerden biri -> ekleme
        notes.append("anlatan kişi (ben) eklendi")
        cleaned.insert(0, {"relation": "ben", "age": None, "lives": "sürekli"})
    if len(speakers) > 1:
        notes.append("tekrarlanan 'ben' atıldı")
        first = speakers[0]
        cleaned = [m for m in cleaned if m.get("relation") != "ben" or m is first]
    return cleaned, notes


def derive_profile(llm: dict, text: str) -> tuple[dict, list[dict], list[str]]:
    """LLM ara çıktısı + metinden son profili (household_profile.schema.json) kodla üretir.
    Dönüş: (profil, temizlenmiş kişi listesi, düzeltme notları)."""
    members, notes = clean_members(llm.get("members") or [], text)
    present = [m for m in members if m.get("lives") in ("sürekli", "ara sıra")]   # deprem anında evde olabilecekler
    permanent = [m for m in members if m.get("lives") == "sürekli"]
    uncertain = size_uncertain_from_text(text)
    stated = stated_size_from_text(text)

    # Kişi sayısı
    if uncertain:
        household_size = None
    elif stated is not None:
        household_size = stated
    elif permanent:
        household_size = len(permanent)
    else:
        household_size = None

    # Hanedeki herkes listelenmiş mi? (değilse "yok" diyemeyiz)
    # Kod bir kişiyi attıysa liste eksik olabilir (model gerçek bir kişiyi yanlış ilişkiyle yazmış olabilir:
    # "kız kardeşim" -> "kız"). Bu durumda sadece "var" denir, asla "yok" denmez.
    dropped = any(n.startswith("metinde geçmeyen kişi atıldı") for n in notes)
    if uncertain or not permanent:
        complete = False
    elif stated is not None:
        complete = len(permanent) >= stated          # metindeki sayı listeyi teyit ediyor
    else:
        complete = not dropped                        # kişi atıldıysa ve sayı yoksa emin olamayız
    # (Notlar: "kız kardeşim" -> model "kız" yazıp kod atarsa gerçek bir kişi kaybolmuş olabilir;
    #  bu yüzden sayı teyidi yoksa sadece "var" denir, asla "yok" denmez.)
    classes = [age_class(m) for m in present]

    def group_flag(group: str, not_group: set):
        if group in classes:
            return True
        if complete and classes and all(c in not_group for c in classes):
            return False
        return None

    profile = {
        "household_size": household_size,
        "has_infant": group_flag("infant", {"child", "adult", "elderly", "adult_or_elderly"}),
        "has_child": group_flag("child", {"infant", "adult", "elderly", "adult_or_elderly"}),
        "has_elderly": group_flag("elderly", {"infant", "child", "adult"}),
        "has_occasional_members": True if any(m.get("lives") == "ara sıra" for m in members) else None,
    }
    for f in NEED_FIELDS:
        profile[f] = llm.get(f)
    return profile, members, notes


# ---------------------------------------------------------------------------
# Hibrit v4 (#25): pets / floor / special_diet için metne bakan kurallar
# v3'ün çıktısını alır, yalnızca bu üç alanı düzeltir. Kurallar "metinde dayanak yoksa değer yazma" yönündedir;
# tek istisna açık "hayvanımız yok" cümlesi ve açık diyet kelimeleri.
# ---------------------------------------------------------------------------

# Metinde hayvan geçtiğini gösteren kelimeler (aksansız, fold() sonrası). Tür → pets değeri.
# Kelime bu köklerden biriyle BAŞLAMALI ("kedimiz", "köpeğimiz" → "kopegimiz"). "kuş" kısa olduğu için yalnızca
# ekli halleri sayılır: "kusur", "kusma", "kuşak" hayvan değildir.
PET_STEMS = {
    "cat": ("kedi",),
    "dog": ("kopek", "kopeg"),
    "bird": ("muhabbet", "kanarya", "papagan"),
    "fish": ("balik", "akvaryum"),
    "other": ("hamster", "tavsan", "kaplumbaga", "iguana", "kirpi", "sincap"),
}
KUS_RE = re.compile(r"kus(u|um|umuz|umuzu|un|umun|a|ta|lar|lari|larimiz|larimizi|larimiz\w*|umuz\w*)?")


def pets_in_text(text_f: str) -> set[str]:
    """fold() edilmiş metinde adı geçen hayvan türleri."""
    turler = set()
    for kelime in re.findall(r"[a-z]+", text_f):
        for tur, kokler in PET_STEMS.items():
            if kelime.startswith(kokler):
                turler.add(tur)
        if KUS_RE.fullmatch(kelime):
            turler.add("bird")
    return turler
# Genel "hayvan yok" cümleleri: "evcil hayvanımız yok", "hayvan beslemiyoruz", "hayvanımız bulunmuyor"
NO_PET_RE = re.compile(
    r"hayvan\w*\s+(yok|bulunmuyor|beslemiyor\w*|bakmiyor\w*|sahibi\s+degil\w*)|hayvan\w*\s+(da\s+)?yok"
)

# Kat bilgisinin metinde geçtiğini gösteren ifadeler: "3. kat", "5. kattayız", "katında", "zemin", "giriş katı",
# "bodrum", "bahçe katı", "çatı katı", "en üst kat". "2+1" oda sayısıdır, buraya girmez.
# "kat" ile başlayan her kelime (katta, katda (yazım hatası), katındayız, katlı…) ama "katılmak", "katkı", "katarakt",
# "katır" hariç.
FLOOR_HINT_RE = re.compile(
    r"(?<![a-z])kat(?!k|il|ir|ar)[a-z]*|zemin|giris kat|bodrum|bahce kat|cati kat|yuksek giris"
)

# Diyetin metinde geçtiğini gösteren ifadeler (aksansız). Pozitif kural: bunlardan biri varsa special_diet = true.
DIET_STRONG_RE = re.compile(r"colyak|glutensiz|gluten|laktoz|ozel mama|ozel beslen|ozel diyet|sonda ile beslen")
# Gıda alerjisi: "alerji/alerjik" aynı cümlede bir gıda kelimesiyle. "polen/ilaç/penisilin alerjisi" sayılmaz.
FOOD_WORDS = (
    "fistik", "findik", "ceviz", "badem", "yumurta", "sut", "susam", "bugday", "soya", "balik", "kabuklu",
    "deniz urun", "cilek", "kivi", "domates", "gida", "yiyecek", "besin", "yemek", "mama",
)
ALLERGY_RE = re.compile(r"alerj\w*")
NEGATION_AFTER_RE = re.compile(r"^\W*(\w+\s+){0,2}(yok|degil|olmayan|bulunmuyor)")
# Diyete dair HERHANGİ bir dayanak (koruma kuralı: LLM true dediyse ve bunların hiçbiri yoksa → null)
DIET_ANY_RE = re.compile(DIET_STRONG_RE.pattern + r"|alerj|diyet|tuzsuz|sekersiz|vegan|vejetaryen|yiyemi|icemi")


def _sentences(text_f: str) -> list[str]:
    return [s for s in SENTENCE_SPLIT_RE.split(text_f) if s.strip()]


def diet_in_text(text_f: str) -> bool:
    """
    Hanedeki bir kişinin özel beslenmesi metinde açıkça geçiyor mu? Cümle cümle bakılır; bir hayvanın anlatıldığı
    cümle sayılmaz ("köpeğimizin özel maması var" kişinin diyeti değildir).
    """
    for sent in _sentences(text_f):
        if pets_in_text(sent):
            continue
        if DIET_STRONG_RE.search(sent) or _food_allergy(sent):
            return True
    return False


def _food_allergy(text_f: str) -> bool:
    for sent in _sentences(text_f):
        for m in ALLERGY_RE.finditer(sent):
            if NEGATION_AFTER_RE.match(sent[m.end():]):
                continue  # "alerjisi yok"
            if any(w in sent for w in FOOD_WORDS):
                return True
    return False


def apply_v4_rules(profile: dict, text: str) -> tuple[dict, list[str]]:
    """
    v3 profilini alır, pets/floor/special_diet'i metne göre düzeltir. Dönüş: (yeni profil, notlar).
    - pets:  tekrarları sil; metinde geçmeyen türü at; metinde hiç hayvan yoksa ve model liste yazdıysa → null;
             model null bıraktıysa ve metinde açık "hayvan yok" cümlesi varsa (ve hiçbir hayvan adı yoksa) → [].
    - floor: metinde kat ifadesi yoksa → null (model sayı uydurmasın).
    - special_diet: bir kişi için açık diyet ifadesi ya da gıda alerjisi varsa → true (hayvanın maması sayılmaz);
             model true dediyse ama metinde diyete dair hiçbir dayanak yoksa (ör. sadece "mama, biberon") → null.
             Asla false yazılmaz.
    """
    p = dict(profile)
    notes: list[str] = []
    t = fold(text)

    # pets
    gecen = pets_in_text(t)
    pets = p.get("pets")
    if pets:
        temiz = sorted({x for x in pets if x in gecen}, key=pets.index)
        if temiz != pets:
            notes.append(f"pets düzeltildi: {pets} -> {temiz or None}")
        p["pets"] = temiz or None
    elif pets is None and not gecen and NO_PET_RE.search(t):
        p["pets"] = []
        notes.append("pets: metinde 'hayvan yok' -> []")

    # floor
    if p.get("floor") is not None and not FLOOR_HINT_RE.search(t):
        notes.append(f"floor: metinde kat ifadesi yok -> null (model {p['floor']} yazmıştı)")
        p["floor"] = None

    # special_diet
    if p.get("special_diet") is not True and diet_in_text(t):
        p["special_diet"] = True
        notes.append("special_diet: metinde diyet/gıda alerjisi -> true")
    elif p.get("special_diet") is True and not DIET_ANY_RE.search(t):
        p["special_diet"] = None
        notes.append("special_diet: metinde diyete dair dayanak yok -> null")
    return p, notes


# ---------------------------------------------------------------------------
# Ortak
# ---------------------------------------------------------------------------

def build_messages(text: str, mode: str) -> list[dict]:
    system, few_shot = (
        (PROMPT_ONLY_SYSTEM_PROMPT, PROMPT_ONLY_FEW_SHOT) if mode == "prompt"
        else (HYBRID_SYSTEM_PROMPT, HYBRID_FEW_SHOT)
    )
    messages = [{"role": "system", "content": system}]
    for example_text, example_json in few_shot:
        messages.append({"role": "user", "content": example_text})
        messages.append({"role": "assistant", "content": json.dumps(example_json, ensure_ascii=False)})
    messages.append({"role": "user", "content": text.strip()})
    return messages


def missing_fields(profile: dict) -> list[str]:
    """null kalan alanlar -> uygulamada kullanıcıya sorulacak sorular. LLM'e değil koda yaptırıyoruz."""
    return [f for f in FIELDS if profile.get(f) is None]


def sanity_warnings(profile: dict) -> list[str]:
    """Şemanın yakalayamadığı mantık tutarsızlıkları (kullanıcıya teyit sorusu olarak dönebilir)."""
    warnings = []
    size = profile.get("household_size")
    if size == 1 and profile.get("has_occasional_members") is not True:
        groups = [g for g in ("has_infant", "has_child") if profile.get(g) is True]
        if groups:
            warnings.append(f"tek kişilik hanede {', '.join(groups)} true")
    return warnings


def schema_errors(validator: Draft202012Validator, obj: dict) -> str | None:
    errors = sorted(validator.iter_errors(obj), key=lambda err: list(err.path))
    if not errors:
        return None
    return "; ".join(f"{'/'.join(map(str, err.path)) or '(root)'}: {err.message}" for err in errors)


def extract_profile(text: str, model: str = DEFAULT_MODEL, mode: str = DEFAULT_MODE, timeout: int = 180) -> dict:
    """
    Dönüş:
      {
        "profile": dict | None,      # son profil (household_profile.schema.json)
        "llm_output": dict | None,   # hibrit yöntemde LLM'in ara çıktısı (kişi listesi vb.)
        "clean_members": list | None,# hibrit: metne göre temizlenmiş kişi listesi
        "corrections": list[str],    # hibrit: kodun yaptığı düzeltmeler (atılan kişi, yaş düzeltmesi...)
        "valid": bool,
        "error": str | None,
        "latency_s": float,
        "missing_fields": list[str],
        "warnings": list[str],
        "raw": str
      }
    """
    if mode not in MODES:
        raise ValueError(f"mode {MODES} içinden biri olmalı: {mode}")

    payload = {
        "model": model,
        "messages": build_messages(text, mode),
        "format": SCHEMA if mode == "prompt" else LLM_SCHEMA,   # Ollama structured output (hybrid_v4 = hybrid ile aynı çağrı)
        "stream": False,
        "keep_alive": "10m",
        "options": {
            "temperature": 0,       # tekrarlanabilir sonuç
            "num_ctx": 4096,        # 8 GB RAM için yeterli ve hafif
            "num_predict": 512,     # cevap üst sınırı: model kişi listesini durmadan uzatıp donmasın (H023)
        },
    }

    result = {
        "profile": None, "llm_output": None, "clean_members": None, "corrections": [], "valid": False, "error": None,
        "latency_s": 0.0, "missing_fields": [], "warnings": [], "raw": "",
    }

    start = time.perf_counter()
    try:
        resp = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as e:
        result["latency_s"] = round(time.perf_counter() - start, 3)
        result["error"] = f"ollama_error: {e}"
        return result
    result["latency_s"] = round(time.perf_counter() - start, 3)

    raw = resp.json().get("message", {}).get("content", "")
    result["raw"] = raw
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as e:
        result["error"] = f"json_parse_error: {e}"
        return result

    if mode in HYBRID_MODES:
        err = schema_errors(LLM_VALIDATOR, parsed)
        if err:
            result["error"] = "llm_schema_error: " + err
            result["llm_output"] = parsed
            return result
        result["llm_output"] = parsed
        profile, clean, notes = derive_profile(parsed, text)
        if mode == "hybrid_v4":
            profile, v4_notes = apply_v4_rules(profile, text)
            notes = notes + v4_notes
        result["clean_members"] = clean
        result["corrections"] = notes
    else:
        profile = parsed

    err = schema_errors(VALIDATOR, profile)
    if err:
        result["error"] = "schema_error: " + err
        result["profile"] = profile
        return result

    result["profile"] = profile
    result["valid"] = True
    result["missing_fields"] = missing_fields(profile)
    result["warnings"] = sanity_warnings(profile)
    return result


def main():
    parser = argparse.ArgumentParser(description="Hane metninden ihtiyaç profili çıkar (Ollama).")
    parser.add_argument("text", nargs="?", help="Hane açıklaması. Verilmezse stdin'den okunur.")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--mode", default=DEFAULT_MODE, choices=MODES)
    args = parser.parse_args()

    text = args.text if args.text else sys.stdin.read()
    if not text.strip():
        parser.error("Metin boş.")

    result = extract_profile(text, model=args.model, mode=args.mode)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["valid"] else 1)


if __name__ == "__main__":
    main()
