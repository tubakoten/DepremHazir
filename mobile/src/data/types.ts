/**
 * Uygulamanın veri sözleşmesi.
 * Mock ve API (FastAPI) kaynakları aynı tipleri döndürür; ekranlar kaynağı bilmez.
 * Alan adları repodaki veriyle hizalı:
 *  - MahalleRisk      ← data/raw/deprem_senaryosu_ibb.csv + tuik_istanbul_mahalle_nufus_temiz.csv (UAVT ile birleşik)
 *  - ToplanmaAlani    ← toplanma_alanlari.xlsx (+ OSM eşleştirme scripti)
 *  - HouseholdProfile ← llm/household_profile.schema.json (v2)
 */

export type Coordinate = { latitude: number; longitude: number };

export type Ilce = {
  id: string; // slug, ör. "kadikoy"
  ad: string; // "Kadıköy"
  pilot: boolean; // risk + toplanma alanı verisi olan ilçe
  merkez: Coordinate;
};

export type Mahalle = {
  id: string; // slug, ör. "kadikoy-acibadem"
  ilceId: string;
  ad: string; // "Acıbadem"
  /** İBB ve TÜİK'i birleştiren anahtar. Gerçek veri bağlanınca dolacak. */
  uavtKodu: string | null;
  /** Pilot ilçelerde OSM poligonunun ağırlık merkezi; diğer ilçelerde null. */
  merkez: Coordinate | null;
};

/** Haritada boyanacak mahalle poligonu (OSM; yalnızca pilot ilçeler). */
export type MahalleSiniri = {
  mahalleId: string;
  ad: string;
  riskSinifi: RiskSinifi | null;
  /** İlk halka dış sınır, varsa sonrakiler delik */
  halkalar: Coordinate[][];
};

export type RiskSinifi = 1 | 2 | 3 | 4 | 5;

/** İBB Deprem Senaryosu Analiz Sonuçları (2020) göstergeleri + TÜİK nüfusu. */
export type MahalleRisk = {
  mahalleId: string;
  uavtKodu: string | null;
  /** 0–100, göreli (belgeler/risk_yontemi.md). data/processed/mahalle_risk.csv yoksa null. */
  riskPuani: number | null;
  aciklama?: string | null;
  riskSinifi: RiskSinifi | null;
  /** İBB ham değerleri, değiştirilmeden. */
  gostergeler: {
    cokAgirHasarliBina: number;
    agirHasarliBina: number;
    ortaHasarliBina: number;
    hafifHasarliBina: number;
    canKaybi: number;
    agirYarali: number;
    hastanedeTedavi: number;
    hafifYarali: number;
    dogalgazBoruHasari: number;
    icmeSuyuBoruHasari: number;
    atikSuBoruHasari: number;
    /** Birim HANE (ilçe kitapçıklarıyla doğrulandı; İBB hane başına 3 kişi kabul ediyor). */
    geciciBarinma: number;
  };
  nufus: number | null; // TÜİK 2025, yalnızca tam UAVT eşleşmesiyle
  kaynaklar: { ad: string; yil: number }[];
  /** İBB dosyasındaki özgün etiketler (TÜİK 2025 adından farklı olabilir, ör. EYÜP → Eyüpsultan). */
  ibbKaydi: { ilce: string; mahalle: string; uavtKodu: string };
  /** "Tahmin değildir" uyarısı — kartta gösterilir. */
  uyari: string;
  /** true ise ekranda mutlaka "Demo değer" etiketi gösterilir. */
  demo: boolean;
};

export type ToplanmaAlani = {
  id: string; // "mal-002", "kad-044"
  ad: string;
  adres: string | null;
  ilceId: string;
  /** Alanın bulunduğu mahalle — en yakın alan komşu mahallede olabilir. */
  mahalleId: string;
  mahalleAd: string;
  alanM2: number | null; // bulunamadıysa null, tahmin edilmez
  alanM2Kaynagi: 'belediye' | 'osm' | null;
  konum: Coordinate | null;
  konumKaynagi: 'belediye' | 'osm' | 'elle' | null;
  /** Mahalle merkezine (ya da kullanıcı konumuna) kuş uçuşu mesafe, metre. */
  mesafeM: number | null;
  /**
   * Yaya yolu ağı (OSM) üzerinde kapıdan kapıya yürüme mesafesi, metre. Liste buna göre sıralı.
   * Ağ yüklü değilse ya da yol bulunamadıysa null (o zaman sıra kuş uçuşu). Ölçüm: data/processed/rota_olcumu.md
   */
  yuruyusM: number | null;
  yuruyusDk: number | null; // ~4,5 km/sa'

  kaynak: string;
  demo: boolean;
};

/** Kullanıcı konumundan bir toplanma alanına yaya yolu (POST /rota/yuru). Mesafeler yaya ağı üzerindedir. */
export type RotaSonucu = {
  alanId: string;
  yuruyusM: number;
  sureDk: number; // ~4,5 km/sa
  cizgi: Coordinate[]; // kullanıcı → yol → alan
  kullaniciDugumM: number; // konumdan yaya ağına kuş uçuşu uzaklık
  kaynak: string;
};

/* ---------- Hane profili (household_profile.schema.json v2) ---------- */

export type PetType = 'cat' | 'dog' | 'bird' | 'fish' | 'other';

/**
 * null = metinde geçmiyor / belirsiz → uygulama kullanıcıya sorar.
 * false = "yok" olarak kabul edilir ve SORULMAZ (en tehlikeli hata yanlış false'tur).
 */
export type HouseholdProfile = {
  household_size: number | null;
  has_infant: boolean | null;
  has_child: boolean | null;
  has_elderly: boolean | null;
  has_occasional_members: boolean | null;
  pregnant: boolean | null;
  mobility_impaired: boolean | null;
  sensory_impaired: boolean | null;
  other_special_needs: boolean | null;
  takes_medication: boolean | null;
  power_or_treatment_dependent: boolean | null;
  special_diet: boolean | null;
  pets: PetType[] | null;
  floor: number | null;
};

export type HouseholdBooleanField = {
  [K in keyof HouseholdProfile]: HouseholdProfile[K] extends boolean | null ? K : never;
}[keyof HouseholdProfile];

/** POST /hane/cikar cevabı (backend → llm/extract.py, hibrit v3). */
export type HaneCikarimSonucu = {
  profil: HouseholdProfile;
  /** null kalan alanlar → kontrol ekranında "Sorulacak" */
  eksikAlanlar: (keyof HouseholdProfile)[];
  /** Kullanıcıya gösterilecek tutarlılık uyarıları (ör. tek kişilik hanede bebek) */
  uyarilar: string[];
  sureSn: number;
  model: string;
};

/* ---------- AFAD kaynakları (rag/, #15) ---------- */

/** POST /kaynaklar/ara cevabındaki bir parça. Cevapta kaynak gösterimi: `${belge}, s. ${sayfa}`. */
export type KaynakParca = {
  id: string; // "afet_cantasi-s1-3"
  belge: string; // "Afet ve Acil Durum Çantası Nasıl Hazırlanmalı?"
  kurum: string; // "AFAD" ya da ekip notu için "DepremHazır ekibi"
  sayfa: number; // fiziksel PDF sayfası (kapak = 1)
  url: string;
  metin: string;
  /** Benzerlik; ölçeği arama yöntemine göre değişir, eşik olarak kullanılmaz. */
  skor: number;
  /** true: AFAD metni değil, ekibin eklediği not → AFAD'ın sözü gibi gösterilmez. */
  ekipNotu: boolean;
};

/** POST /kaynaklar/ara {soru, k} cevabı. */
export type KaynakAramaSonucu = {
  parcalar: KaynakParca[];
  aramaYontemi: string; // "gemini:gemini-embedding-001" ya da "bm25"
  /** true: varsayılan yönteme ulaşılamadı (anahtar/internet yok), bm25 ile arandı. */
  yedek: boolean;
};

/* ---------- Asistan ---------- */

export type AsistanCevap = {
  cevap: string;
  kaynaklar: { baslik: string; kurum: string; id?: string; sayfa?: number; url?: string | null }[];
  kaynaktaVar?: boolean;
  aramaYontemi?: string;
  demo: boolean;
};

/* ---------- Veri kaynağı bilgisi (ekranlardaki "Veri kaynağı" kutusu) ---------- */

export type VeriKaynagiBilgisi = {
  ad: string;
  url?: string;
  aciklama: string;
  surum: string;
  guncelleme: string; // YYYY-MM-DD
};
