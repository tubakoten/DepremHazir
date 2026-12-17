import { mesafeMetre } from '@/lib/utils';
import type { Coordinate, Mahalle, MahalleRisk, RotaSonucu, ToplanmaAlani } from '../types';

/**
 * DEMO DEĞERLER — gerçek İBB/TÜİK sayıları DEĞİLDİR.
 * Mahalle id'sinden deterministik üretilir ki her açılışta aynı görünsün.
 * Gerçek veri: backend GET /mahalleler/{id}/risk (data/raw/deprem_senaryosu_ibb.csv).
 * Şekil, gerçek API cevabıyla aynıdır (riskPuani / riskSinifi henüz null).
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
  return {
    mahalleId: mahalle.id,
    uavtKodu: mahalle.uavtKodu,
    riskPuani: null,
    riskSinifi: null,
    gostergeler: {
      cokAgirHasarliBina: n(2, 40),
      agirHasarliBina: n(10, 120),
      ortaHasarliBina: n(40, 400),
      hafifHasarliBina: n(100, 900),
      canKaybi: n(0, 60),
      agirYarali: n(0, 40),
      hastanedeTedavi: n(5, 150),
      hafifYarali: n(20, 500),
      dogalgazBoruHasari: n(0, 2),
      icmeSuyuBoruHasari: n(0, 2),
      atikSuBoruHasari: n(0, 3),
      geciciBarinma: n(150, 1500),
    },
    nufus: n(8000, 45000),
    kaynaklar: [
      { ad: 'İBB Deprem Senaryosu Analiz Sonuçları', yil: 2020 },
      { ad: 'TÜİK ADNKS mahalle nüfusu', yil: 2025 },
    ],
    ibbKaydi: {
      ilce: mahalle.ilceId.toLocaleUpperCase('tr'),
      mahalle: mahalle.ad.toLocaleUpperCase('tr'),
      uavtKodu: mahalle.uavtKodu ?? '—',
    },
    uyari: 'Bu sayılar demo içindir; gerçek İBB/TÜİK verisi API modunda gelir.',
    demo: true,
  };
}

/** Her mahalle için 2 temsili toplanma alanı (gerçek alan adı/konumu DEĞİL). Merkezi olmayan mahallede boş. */
export function mockToplanmaAlanlari(mahalle: Mahalle): ToplanmaAlani[] {
  const merkez = mahalle.merkez;
  if (!merkez) return [];
  const r = seeded(mahalle.id + ':toplanma');
  return ['A', 'B'].map((harf, i) => {
    const dLat = (r() - 0.5) * 0.008;
    const dLng = (r() - 0.5) * 0.01;
    const konum = { latitude: merkez.latitude + dLat, longitude: merkez.longitude + dLng };
    const alanM2 = mahalle.ilceId === 'kadikoy' ? null : Math.round(1500 + r() * 9000);
    return {
      id: `${mahalle.id}-ta-${i + 1}`,
      ad: `Temsili toplanma alanı ${harf}`,
      adres: null,
      ilceId: mahalle.ilceId,
      mahalleId: mahalle.id,
      mahalleAd: mahalle.ad,
      alanM2,
      alanM2Kaynagi: alanM2 ? ('belediye' as const) : null,
      konum,
      konumKaynagi: null,
      mesafeM: Math.round(mesafeMetre(merkez, konum)),
      yuruyusM: null, // demo: yürüme hesaplanmaz, kuş uçuşu gösterilir
      yuruyusDk: null,
      kaynak: 'Demo — API modunda belediye listesi gelir',
      demo: true,
    };
  }).sort((a, b) => (a.mesafeM ?? 0) - (b.mesafeM ?? 0));
}

/** Mock: seçili mahallenin temsili alanları, kullanıcı konumuna göre (5 km sınırı; backend ayrıca pilot dışını [] yapar). */
export function mockYakindakiler(konum: Coordinate, mahalle: Mahalle): ToplanmaAlani[] {
  return mockToplanmaAlanlari(mahalle)
    .flatMap((a) => (a.konum ? [{ ...a, mesafeM: Math.round(mesafeMetre(konum, a.konum)) }] : []))
    .filter((a) => a.mesafeM <= 5000)
    .sort((a, b) => a.mesafeM - b.mesafeM);
}

/** Demo: gerçek yol değil, düz çizgi. Yürüme mesafesini kuş uçuşunun ~%25 fazlası kabul eder. */
export function mockRota(konum: Coordinate, alan: ToplanmaAlani): RotaSonucu {
  if (!alan.konum) throw new Error('Demo alanın konumu yok');
  const yuruyus = Math.round(mesafeMetre(konum, alan.konum) * 1.25);
  return {
    alanId: alan.id,
    yuruyusM: yuruyus,
    sureDk: Math.ceil(yuruyus / 75),
    cizgi: [konum, alan.konum],
    kullaniciDugumM: 0,
    kaynak: 'Demo: düz çizgi (gerçek yol değil)',
  };
}
