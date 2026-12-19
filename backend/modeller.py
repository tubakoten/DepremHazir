"""
API cevap modelleri.

Alan adları mobile/src/data/types.ts ile BİREBİR aynıdır (camelCase dahil).
Birini değiştirirseniz diğerini de değiştirin; tests/test_api.py iki dosyanın uyumunu kontrol eder.
"""

from typing import Literal

from pydantic import BaseModel, Field

PetType = Literal["cat", "dog", "bird", "fish", "other"]


class Coordinate(BaseModel):
    latitude: float
    longitude: float


class Ilce(BaseModel):
    id: str = Field(description='Slug, ör. "kadikoy"')
    ad: str = Field(description='TÜİK 2025 yazımı, ör. "Kadıköy"')
    pilot: bool = Field(description="Toplanma alanı verisi olan pilot ilçe (Kadıköy, Maltepe)")
    merkez: Coordinate = Field(description="YAKLAŞIK, elle girildi (data/manual/yaklasik_konumlar.json)")


class Mahalle(BaseModel):
    id: str = Field(description='Slug, ör. "kadikoy-acibadem"')
    ilceId: str
    ad: str = Field(description="TÜİK 2025 yazımı (güncel idari ad)")
    uavtKodu: str | None
    merkez: Coordinate | None = Field(
        description="Pilot ilçelerde OSM poligonunun ağırlık merkezi; diğer ilçelerde null"
    )


class MahalleSiniri(BaseModel):
    """Haritada boyanacak mahalle poligonu (OSM, data/processed/mahalle_sinirlari_pilot.geojson)."""

    mahalleId: str
    ad: str
    riskSinifi: Literal[1, 2, 3, 4, 5] | None
    halkalar: list[list[Coordinate]] = Field(description="İlk halka dış sınır, varsa sonrakiler delik")


class ToplanmaAlani(BaseModel):
    """Belediye toplanma alanı listesi (data/raw/toplanma_alanlari.xlsx) + OSM ile tamamlanan koordinat/m²."""

    id: str = Field(description='Kayıt kimliği, ör. "mal-002", "kad-044"')
    ad: str = Field(description="Belediye listesindeki ad (okunur yazıma çevrilmiş)")
    adres: str | None
    ilceId: str
    mahalleId: str = Field(description="Alanın bulunduğu mahalle (sorgulanan mahalleden farklı olabilir: komşu)")
    mahalleAd: str
    alanM2: int | None = Field(description="Yoksa null; tahmin edilmez")
    alanM2Kaynagi: Literal["belediye", "osm"] | None
    konum: Coordinate | None
    konumKaynagi: Literal["belediye", "osm", "elle"] | None
    mesafeM: int | None = Field(description="Referans noktasına kuş uçuşu mesafe (m)")
    yuruyusM: int | None = Field(
        None, description="Yaya ağı üzerinde kapıdan kapıya yürüme mesafesi (m). Ağ yoksa / yol yoksa null"
    )
    yuruyusDk: int | None = Field(None, description="~4,5 km/sa ile dakika (yukarı yuvarlanmış)")
    kaynak: str
    demo: bool = False


class Gostergeler(BaseModel):
    """İBB Deprem Senaryosu Analiz Sonuçları (2020) — ham değerler, değiştirilmeden."""

    cokAgirHasarliBina: int
    agirHasarliBina: int
    ortaHasarliBina: int
    hafifHasarliBina: int
    canKaybi: int
    agirYarali: int
    hastanedeTedavi: int
    hafifYarali: int
    dogalgazBoruHasari: int
    icmeSuyuBoruHasari: int
    atikSuBoruHasari: int
    geciciBarinma: int


class Kaynak(BaseModel):
    ad: str
    yil: int


class IbbKaydi(BaseModel):
    """İBB dosyasındaki özgün satırın etiketleri. Ad, TÜİK 2025 adından farklı olabilir (ör. EYÜP → Eyüpsultan)."""

    ilce: str
    mahalle: str
    uavtKodu: str


class MahalleRisk(BaseModel):
    aciklama: str | None = None
    mahalleId: str
    uavtKodu: str | None
    riskPuani: float | None = Field(description="Yöntem belgelenene kadar null")
    riskSinifi: Literal[1, 2, 3, 4, 5] | None = Field(description="Yöntem belgelenene kadar null")
    gostergeler: Gostergeler
    nufus: int | None = Field(description="TÜİK 2025 (ADNKS), yalnızca tam UAVT eşleşmesiyle")
    kaynaklar: list[Kaynak]
    ibbKaydi: IbbKaydi
    uyari: str
    demo: bool = False


class HouseholdProfile(BaseModel):
    """llm/household_profile.schema.json (v2). null = metinde geçmiyor → uygulama sorar."""

    household_size: int | None
    has_infant: bool | None
    has_child: bool | None
    has_elderly: bool | None
    has_occasional_members: bool | None
    pregnant: bool | None
    mobility_impaired: bool | None
    sensory_impaired: bool | None
    other_special_needs: bool | None
    takes_medication: bool | None
    power_or_treatment_dependent: bool | None
    special_diet: bool | None
    pets: list[PetType] | None
    floor: int | None


class HaneCikarIstek(BaseModel):
    metin: str = Field(min_length=5, max_length=1000, description="Kullanıcının kendi cümleleriyle hane anlatımı")


class HaneCikarimSonucu(BaseModel):
    profil: HouseholdProfile
    eksikAlanlar: list[str] = Field(description="null kalan alanlar → kullanıcıya sorulacak")
    uyarilar: list[str] = Field(description="Kullanıcıya gösterilecek tutarlılık uyarıları")
    sureSn: float
    model: str


class YakinAlanIstek(BaseModel):
    """Kullanıcının o anki konumu. POST gövdesinde gelir: URL'ye / erişim kaydına girmez, saklanmaz."""

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    limit: int = Field(3, ge=1, le=20)


class RotaIstek(BaseModel):
    """Kullanıcının konumu ve hedef toplanma alanı. POST gövdesinde gelir: URL'ye / erişim kaydına girmez."""

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    alanId: str = Field(min_length=1, max_length=40)


class RotaSonucu(BaseModel):
    alanId: str
    yuruyusM: int = Field(description="Kapıdan kapıya yürüme mesafesi (m): konum→ağ + ağ üzerindeki yol + ağ→alan")
    sureDk: int = Field(description="Ortalama 4,5 km/sa yürüyüşle dakika (yukarı yuvarlanmış)")
    cizgi: list[Coordinate] = Field(description="Kullanıcı → yol düğümleri → alan. Harita için çizgi.")
    kullaniciDugumM: int = Field(description="Konumdan yaya ağındaki en yakın düğüme kuş uçuşu mesafe (m)")
    kaynak: str


class KaynakAramaIstek(BaseModel):
    soru: str = Field(min_length=3, max_length=500, description="Kullanıcının sorusu ya da plan için üretilen arama cümlesi")
    k: int = Field(4, ge=1, le=10, description="Kaç parça dönsün")


class KaynakParca(BaseModel):
    """AFAD belgelerinden bir parça (rag/data/chunks.jsonl). Cevapta kaynak: belge + sayfa."""

    id: str = Field(description='Parça kimliği, ör. "afet_cantasi-s1-3"')
    belge: str = Field(description="Belge başlığı (data/afad/KAYNAKLAR.md)")
    kurum: str = Field(description='"AFAD" ya da ekip notu için "DepremHazır ekibi"')
    sayfa: int = Field(description="Fiziksel PDF sayfası (kapak = 1)")
    url: str
    metin: str
    skor: float = Field(description="Benzerlik; ölçeği arama yöntemine göre değişir, eşik olarak kullanılmaz")
    ekipNotu: bool = Field(description="true: AFAD metni değil, ekibin eklediği not; AFAD'ın sözü gibi sunulmaz")


class KaynakAramaSonucu(BaseModel):
    parcalar: list[KaynakParca]
    aramaYontemi: str = Field(description='Kullanılan yöntem, ör. "gemini:gemini-embedding-001" ya da "bm25"')
    yedek: bool = Field(description="true: varsayılan yönteme ulaşılamadı, bm25 ile arandı")


class Saglik(BaseModel):
    durum: str
    ilceSayisi: int
    mahalleSayisi: int
    riskVerisiOlanMahalle: int


class AsistanIstek(BaseModel):
    model_config = {"str_strip_whitespace": True, "extra": "forbid"}
    soru: str = Field(min_length=1, max_length=500)
    profil: HouseholdProfile | None = None


class AsistanKaynak(BaseModel):
    id: str
    baslik: str
    kurum: Literal["AFAD"]
    sayfa: int = Field(gt=0)
    url: str | None


class AsistanCevap(BaseModel):
    cevap: str
    kaynaklar: list[AsistanKaynak]
    kaynaktaVar: bool
    demo: Literal[False] = False
    aramaYontemi: str


class PlanProfili(HouseholdProfile):
    model_config = {"extra": "forbid", "strict": True}
    household_size: int | None = Field(ge=1)
    floor: int | None = Field(ge=-3, le=60)


class PlanIstek(BaseModel):
    model_config = {"extra": "forbid", "strict": True}
    profil: PlanProfili
    uavtKodu: str = Field(pattern=r"^[0-9]{1,12}$")
    onaylandi: bool = Field(description="Hane profilinin kullanıcı tarafından onaylandığı bilgisi")


class PlanMaddesi(BaseModel):
    metin: str
    kaynakId: str
    belge: str
    sayfa: int = Field(ge=1)


class PlanBolumu(BaseModel):
    baslik: str
    maddeler: list[PlanMaddesi] = Field(min_length=1)


class PlanSonucu(BaseModel):
    bolumler: list[PlanBolumu] = Field(min_length=4, max_length=4)
    riskSinifi: int | None
    yontem: Literal["gemini", "karma", "yerel"]
