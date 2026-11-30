import type { Mahalle, MahalleRisk, RiskSinifi, ToplanmaAlani } from '../types';

/**
 * DEMO DEĞERLER — gerçek İBB/TÜİK sayıları DEĞİLDİR.
 * Mahalle id'sinden deterministik üretilir ki her açılışta aynı görünsün.
 * Gerçek veri: data/raw/deprem_senaryosu_ibb.csv (backend /mahalleler/{uavt}/risk).
 */
function seeded(id: string) {
  let h = 2166136261;
  for (let i = 0; i < id.length; i++) {
    h ^= id.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return () => {
    h ^= h << 13;
    h ^= h >>> 17;
    h ^= h << 5;
    return ((h >>> 0) % 10000) / 10000;
  };
}

export function mockRisk(mahalle: Mahalle): MahalleRisk {
  const r = seeded(mahalle.id);
  const n = (min: number, max: number) => Math.round(min + r() * (max - min));
  const sinif = (1 + Math.floor(r() * 5)) as RiskSinifi;
  return {
    mahalleId: mahalle.id,
    uavtKodu: mahalle.uavtKodu,
    riskSinifi: sinif,
    gostergeler: {
      cokAgirHasarliBina: n(2, 40),
      agirHasarliBina: n(10, 120),
      ortaHasarliBina: n(40, 400),
      hafifHasarliBina: n(100, 900),
      canKaybi: n(0, 60),
      agirYarali: n(0, 40),
      hastanedeTedavi: n(5, 150),
      hafifYarali: n(20, 500),
      geciciBarinma: n(150, 1500),
    },
    nufus: n(8000, 45000),
    kaynaklar: [
      { ad: 'İBB Deprem Senaryosu Analiz Sonuçları', yil: 2020 },
      { ad: 'TÜİK ADNKS mahalle nüfusu', yil: 2025 },
    ],
    demo: true,
  };
}

/** Her mahalle için 2 temsili toplanma alanı (gerçek alan adı/konumu DEĞİL). */
export function mockToplanmaAlanlari(mahalle: Mahalle): ToplanmaAlani[] {
  const r = seeded(mahalle.id + ':toplanma');
  return ['A', 'B'].map((harf, i) => {
    const dLat = (r() - 0.5) * 0.008;
    const dLng = (r() - 0.5) * 0.01;
    return {
      id: `${mahalle.id}-ta-${i + 1}`,
      ad: `Temsili toplanma alanı ${harf}`,
      ilceId: mahalle.ilceId,
      mahalleId: mahalle.id,
      // Kadıköy listesinde m² yok; demo da bunu yansıtsın
      alanM2: mahalle.ilceId === 'kadikoy' ? null : Math.round(1500 + r() * 9000),
      konum: {
        latitude: mahalle.merkez.latitude + dLat,
        longitude: mahalle.merkez.longitude + dLng,
      },
      kaynak: 'Demo — toplanma_alanlari.xlsx bağlanınca değişecek',
      demo: true,
    };
  });
}
