/**
 * Ekranların veri aldığı TEK yer. Her repository'nin bir mock bir de api uygulaması var;
 * hangisinin kullanılacağı config.ts'deki DATA_SOURCE ve aşağıdaki API_HAZIR ile seçilir.
 *
 * Önerilen FastAPI uçları (backend yazılırken bu sözleşmeye uyulursa mobil tarafta değişiklik gerekmez):
 *   GET  /ilceler                              → Ilce[]
 *   GET  /ilceler/{ilceId}/mahalleler          → Mahalle[]
 *   GET  /mahalleler/{mahalleId}/risk          → MahalleRisk        (İBB senaryo + TÜİK, UAVT ile birleşik)
 *   GET  /mahalleler/{mahalleId}/toplanma-alanlari → ToplanmaAlani[] (mahalle merkezine en yakın 3)
 *   POST /toplanma-alanlari/yakin { latitude, longitude, limit } → ToplanmaAlani[] (kullanıcı konumuna en yakın; 5 km içinde)
 *   POST /hane/cikar        { metin }          → HouseholdProfile   (llm/extract.py, hibrit)
 *   POST /asistan/sor       { soru, profil }   → AsistanCevap       (Gemini + AFAD RAG)
 */
import { DATA_SOURCE, MOCK_DELAY_MS } from './config';
import { ApiError, getWithOfflineCache, http, onbellegeAl } from './http';
import { mockCevap } from './mock/asistan';
import { mockHaneCikar } from './mock/haneCikarici';
import { ILCELER, KONUM_KAYNAGI, MAHALLELER } from './mock/konum';
import { mockRisk, mockRota, mockToplanmaAlanlari, mockYakindakiler } from './mock/riskVeToplanma';
import type {
  AsistanCevap,
  Coordinate,
  HaneCikarimSonucu,
  HouseholdProfile,
  Ilce,
  Mahalle,
  MahalleRisk,
  MahalleSiniri,
  ToplanmaAlani,
  VeriKaynagiBilgisi,
  RotaSonucu,
} from './types';

const wait = <T>(v: T) => new Promise<T>((r) => setTimeout(() => r(v), MOCK_DELAY_MS));

/* ---------------- Konum ---------------- */

export interface KonumRepository {
  kaynak: VeriKaynagiBilgisi;
  ilceler(): Promise<Ilce[]>;
  mahalleler(ilceId: string): Promise<Mahalle[]>;
  mahalle(mahalleId: string): Promise<Mahalle | undefined>;
  /** Haritada boyanacak poligonlar (backend: OSM, pilot ilçeler). Mock'ta yok. */
  sinirlar(ilceId: string): Promise<MahalleSiniri[]>;
}

const mockKonum: KonumRepository = {
  kaynak: KONUM_KAYNAGI,
  ilceler: () => wait(ILCELER),
  mahalleler: (ilceId) => wait(MAHALLELER.filter((m) => m.ilceId === ilceId)),
  mahalle: (id) => wait(MAHALLELER.find((m) => m.id === id)),
  sinirlar: () => wait([]),
};

const apiKonum: KonumRepository = {
  kaynak: KONUM_KAYNAGI,
  ilceler: () => getWithOfflineCache<Ilce[]>('/ilceler'),
  mahalleler: (ilceId) => getWithOfflineCache<Mahalle[]>(`/ilceler/${ilceId}/mahalleler`),
  mahalle: (id) => getWithOfflineCache<Mahalle>(`/mahalleler/${id}`),
  sinirlar: (ilceId) => getWithOfflineCache<MahalleSiniri[]>(`/ilceler/${ilceId}/mahalle-sinirlari`),
};

/* ---------------- Risk ---------------- */

export interface RiskRepository {
  mahalleRiski(mahalle: Mahalle): Promise<MahalleRisk>;
}

const mockRiskRepo: RiskRepository = {
  mahalleRiski: (m) => wait(mockRisk(m)),
};

const apiRiskRepo: RiskRepository = {
  mahalleRiski: (m) => getWithOfflineCache<MahalleRisk>(`/mahalleler/${m.id}/risk`),
};

/* ---------------- Toplanma alanları ---------------- */

export interface ToplanmaRepository {
  mahalledekiler(mahalle: Mahalle): Promise<ToplanmaAlani[]>;
  /**
   * Kullanıcının o anki konumuna en yakın alanlar (seçili mahalleden bağımsız; 5 km içinde yoksa []).
   * Konum kişisel veri: POST gövdesinde gider, önbelleğe yazılmaz.
   */
  yakindakiler(konum: Coordinate, mahalle: Mahalle): Promise<ToplanmaAlani[]>;
  /**
   * Kullanıcı konumundan alana yürüme rotası. Konum POST gövdesinde gider, önbelleğe yazılmaz.
   * Yalnızca pilot ilçelerde ve yaya ağı yüklüyse çalışır; yoksa ApiError (Türkçe mesaj) fırlatır.
   */
  yuruyusRotasi(konum: Coordinate, alan: ToplanmaAlani): Promise<RotaSonucu>;
}

const mockToplanma: ToplanmaRepository = {
  mahalledekiler: (m) => wait(mockToplanmaAlanlari(m)),
  yakindakiler: (konum, m) => wait(mockYakindakiler(konum, m)),
  yuruyusRotasi: (konum, alan) => wait(mockRota(konum, alan)),
};

const apiToplanma: ToplanmaRepository = {
  mahalledekiler: (m) =>
    getWithOfflineCache<ToplanmaAlani[]>(`/mahalleler/${m.id}/toplanma-alanlari`),
  yakindakiler: (konum) =>
    http.post<ToplanmaAlani[]>('/toplanma-alanlari/yakin', { ...konum, limit: 3 }),
  yuruyusRotasi: (konum, alan) =>
    http.post<RotaSonucu>('/rota/yuru', { ...konum, alanId: alan.id }),
};

/* ---------------- Hane profili ---------------- */

export interface HaneRepository {
  cikar(metin: string): Promise<HaneCikarimSonucu>;
}

const mockHane: HaneRepository = {
  cikar: (metin) => {
    const profil = mockHaneCikar(metin);
    const eksikAlanlar = (Object.keys(profil) as (keyof HouseholdProfile)[]).filter((k) => profil[k] === null);
    return wait({ profil, eksikAlanlar, uyarilar: [], sureSn: 0, model: 'demo-kurallar' });
  },
};

const apiHane: HaneRepository = {
  // Backend Ollama'yı 20 sn bekliyor; ağ payıyla 25 sn
  cikar: (metin) => http.post<HaneCikarimSonucu>('/hane/cikar', { metin }, 25000),
};

/* ---------------- Asistan ---------------- */

export interface AsistanRepository {
  sor(soru: string, profil: HouseholdProfile | null): Promise<AsistanCevap>;
}

const mockAsistan: AsistanRepository = {
  sor: (soru) => wait(mockCevap(soru)),
};

const apiAsistan: AsistanRepository = {
  async sor(soru, profil) {
    try {
      const yanit = await http.post<AsistanCevap>('/asistan/sor', { soru, profil }, 65000);
      // TypeScript, ağdan gelen JSON verisini çalışma anında doğrulamaz.
      if (
        typeof yanit?.cevap !== 'string' || !yanit.cevap.trim() ||
        yanit.demo !== false || !Array.isArray(yanit.kaynaklar) ||
        (yanit.kaynaktaVar !== undefined && yanit.kaynaktaVar !== (yanit.kaynaklar.length > 0)) ||
        !yanit.kaynaklar.every((k) =>
          k?.kurum === 'AFAD' && typeof k.baslik === 'string' && k.baslik.trim() &&
          (k.id === undefined || typeof k.id === 'string') &&
          (k.sayfa === undefined || (Number.isInteger(k.sayfa) && k.sayfa > 0)) &&
          (k.url == null || typeof k.url === 'string')
        )
      ) {
        throw new ApiError('Geçersiz asistan yanıtı. Lütfen tekrar deneyin.', 502);
      }
      return yanit;
    } catch (error) {
      if (error instanceof ApiError && !error.status) {
        throw new ApiError('Asistan internet bağlantısı gerektirir');
      }
      throw error;
    }
  },
};

/* ---------------- Dışa aktarım ---------------- */

/**
 * API modunda hangi uçların backend'de HAZIR olduğu. Hazır olmayanlar mock'ta kalır,
 * böylece backend parça parça yazılırken uygulama hep çalışır.
 * Backend'e yeni uç eklenince ilgili satırı true yapın.
 */
const API_HAZIR = {
  konum: true, // GET /ilceler, /ilceler/{id}/mahalleler, /mahalle-sinirlari, /mahalleler/{id}   (#7, #4)
  risk: true, // GET /mahalleler/{id}/risk                                    (issue #7)
  toplanma: true, // GET /mahalleler/{id}/toplanma-alanlari (#8)
  hane: true, // POST /hane/cikar → llm/extract.py (qwen2.5:3b)      (issue #12)
  asistan: true, // POST /asistan/sor
} as const;

const api = DATA_SOURCE === 'api';
const kullan = (uc: keyof typeof API_HAZIR) => api && API_HAZIR[uc];

export const konumRepo = kullan('konum') ? apiKonum : mockKonum;
export const riskRepo = kullan('risk') ? apiRiskRepo : mockRiskRepo;
export const toplanmaRepo = kullan('toplanma') ? apiToplanma : mockToplanma;
export const haneRepo = kullan('hane') ? apiHane : mockHane;
export const asistanRepo = kullan('asistan') ? apiAsistan : mockAsistan;

/** Hane çıkarma ekranındaki "Demo analiz · Canlı AI kullanılmaz" notu için */
export const isDemoData = !kullan('hane');
/** Asistan ekranındaki "Demo · Canlı AI yok" rozeti için */
export const isAsistanDemo = !kullan('asistan');

/* ---------------- Çevrimdışı hazırlık (#26) ---------------- */

/**
 * Seçili mahallenin internetsiz gerekecek sunucu verisini şimdi indirip cihaza yazar:
 * ilçe/mahalle listesi, mahalle sınırları (harita), risk kartı, toplanma alanları.
 * Ağ yoksa hata verir. Sunucunun "bu mahallede yok" cevabı (ör. risk 404) hata sayılmaz: kaydedilecek veri yok.
 * Mock modunda veri zaten uygulamanın içinde, bir şey yapmaz.
 */
export async function cevrimdisiHazirla(ilce: Ilce, mahalle: Mahalle): Promise<void> {
  if (!api) return;
  const yollar = [
    '/ilceler',
    `/ilceler/${ilce.id}/mahalleler`,
    `/mahalleler/${mahalle.id}`,
    ...(kullan('konum') ? [`/ilceler/${ilce.id}/mahalle-sinirlari`] : []),
    ...(kullan('risk') ? [`/mahalleler/${mahalle.id}/risk`] : []),
    ...(kullan('toplanma') ? [`/mahalleler/${mahalle.id}/toplanma-alanlari`] : []),
  ];
  const sonuclar = await Promise.allSettled(yollar.map(onbellegeAl));
  const agHatasi = sonuclar.find(
    (r) => r.status === 'rejected' && !(r.reason instanceof ApiError && r.reason.status),
  );
  if (agHatasi) throw new ApiError('Sunucuya ulaşılamadı. İnternete bağlıyken tekrar deneyin.');
}
