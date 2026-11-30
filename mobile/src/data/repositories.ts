/**
 * Ekranların veri aldığı TEK yer. Her repository'nin bir mock bir de api uygulaması var;
 * hangisinin kullanılacağı config.ts'deki DATA_SOURCE ile seçilir.
 *
 * Önerilen FastAPI uçları (backend yazılırken bu sözleşmeye uyulursa mobil tarafta değişiklik gerekmez):
 *   GET  /ilceler                              → Ilce[]
 *   GET  /ilceler/{ilceId}/mahalleler          → Mahalle[]
 *   GET  /mahalleler/{mahalleId}/risk          → MahalleRisk        (İBB senaryo + TÜİK, UAVT ile birleşik)
 *   GET  /mahalleler/{mahalleId}/toplanma-alanlari → ToplanmaAlani[] (toplanma_alanlari.xlsx + OSM)
 *   POST /hane/cikar        { metin }          → HouseholdProfile   (llm/extract.py, hibrit)
 *   POST /asistan/sor       { soru, profil }   → AsistanCevap       (Gemini + AFAD RAG)
 */
import { DATA_SOURCE, MOCK_DELAY_MS } from './config';
import { getWithOfflineCache, http } from './http';
import { mockCevap } from './mock/asistan';
import { mockHaneCikar } from './mock/haneCikarici';
import { ILCELER, KONUM_KAYNAGI, MAHALLELER } from './mock/konum';
import { mockRisk, mockToplanmaAlanlari } from './mock/riskVeToplanma';
import type {
  AsistanCevap,
  HouseholdProfile,
  Ilce,
  Mahalle,
  MahalleRisk,
  ToplanmaAlani,
  VeriKaynagiBilgisi,
} from './types';

const wait = <T>(v: T) => new Promise<T>((r) => setTimeout(() => r(v), MOCK_DELAY_MS));

/* ---------------- Konum ---------------- */

export interface KonumRepository {
  kaynak: VeriKaynagiBilgisi;
  ilceler(): Promise<Ilce[]>;
  mahalleler(ilceId: string): Promise<Mahalle[]>;
  mahalle(mahalleId: string): Promise<Mahalle | undefined>;
}

const mockKonum: KonumRepository = {
  kaynak: KONUM_KAYNAGI,
  ilceler: () => wait(ILCELER),
  mahalleler: (ilceId) => wait(MAHALLELER.filter((m) => m.ilceId === ilceId)),
  mahalle: (id) => wait(MAHALLELER.find((m) => m.id === id)),
};

const apiKonum: KonumRepository = {
  kaynak: KONUM_KAYNAGI,
  ilceler: () => getWithOfflineCache<Ilce[]>('/ilceler'),
  mahalleler: (ilceId) => getWithOfflineCache<Mahalle[]>(`/ilceler/${ilceId}/mahalleler`),
  mahalle: (id) => getWithOfflineCache<Mahalle>(`/mahalleler/${id}`),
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
}

const mockToplanma: ToplanmaRepository = {
  mahalledekiler: (m) => wait(mockToplanmaAlanlari(m)),
};

const apiToplanma: ToplanmaRepository = {
  mahalledekiler: (m) =>
    getWithOfflineCache<ToplanmaAlani[]>(`/mahalleler/${m.id}/toplanma-alanlari`),
};

/* ---------------- Hane profili ---------------- */

export interface HaneRepository {
  cikar(metin: string): Promise<HouseholdProfile>;
}

const mockHane: HaneRepository = {
  cikar: (metin) => wait(mockHaneCikar(metin)),
};

const apiHane: HaneRepository = {
  cikar: (metin) => http.post<HouseholdProfile>('/hane/cikar', { metin }),
};

/* ---------------- Asistan ---------------- */

export interface AsistanRepository {
  sor(soru: string, profil: HouseholdProfile | null): Promise<AsistanCevap>;
}

const mockAsistan: AsistanRepository = {
  sor: (soru) => wait(mockCevap(soru)),
};

const apiAsistan: AsistanRepository = {
  sor: (soru, profil) => http.post<AsistanCevap>('/asistan/sor', { soru, profil }),
};

/* ---------------- Dışa aktarım ---------------- */

const api = DATA_SOURCE === 'api';

export const konumRepo = api ? apiKonum : mockKonum;
export const riskRepo = api ? apiRiskRepo : mockRiskRepo;
export const toplanmaRepo = api ? apiToplanma : mockToplanma;
export const haneRepo = api ? apiHane : mockHane;
export const asistanRepo = api ? apiAsistan : mockAsistan;
export const isDemoData = !api;
