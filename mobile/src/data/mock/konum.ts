import type { Ilce, Mahalle, VeriKaynagiBilgisi } from '../types';

/**
 * İstanbul'un 39 ilçesi. Pilot ilçeler (Kadıköy, Maltepe) dışında mahalle listesi yok;
 * gerçek kaynak bağlanınca API'den gelecek.
 * Merkez koordinatları yaklaşıktır (demo).
 */
export const ILCELER: Ilce[] = [
  ['adalar', 'Adalar', 40.876, 29.091],
  ['arnavutkoy', 'Arnavutköy', 41.185, 28.74],
  ['atasehir', 'Ataşehir', 40.984, 29.106],
  ['avcilar', 'Avcılar', 40.979, 28.721],
  ['bagcilar', 'Bağcılar', 41.039, 28.856],
  ['bahcelievler', 'Bahçelievler', 41.0, 28.861],
  ['bakirkoy', 'Bakırköy', 40.98, 28.872],
  ['basaksehir', 'Başakşehir', 41.093, 28.802],
  ['bayrampasa', 'Bayrampaşa', 41.046, 28.903],
  ['besiktas', 'Beşiktaş', 41.043, 29.007],
  ['beykoz', 'Beykoz', 41.134, 29.092],
  ['beylikduzu', 'Beylikdüzü', 40.982, 28.64],
  ['beyoglu', 'Beyoğlu', 41.037, 28.977],
  ['buyukcekmece', 'Büyükçekmece', 41.02, 28.585],
  ['catalca', 'Çatalca', 41.143, 28.461],
  ['cekmekoy', 'Çekmeköy', 41.033, 29.178],
  ['esenler', 'Esenler', 41.043, 28.876],
  ['esenyurt', 'Esenyurt', 41.033, 28.677],
  ['eyupsultan', 'Eyüpsultan', 41.048, 28.934],
  ['fatih', 'Fatih', 41.017, 28.949],
  ['gaziosmanpasa', 'Gaziosmanpaşa', 41.067, 28.912],
  ['gungoren', 'Güngören', 41.022, 28.873],
  ['kadikoy', 'Kadıköy', 40.99, 29.03],
  ['kagithane', 'Kağıthane', 41.079, 28.973],
  ['kartal', 'Kartal', 40.906, 29.19],
  ['kucukcekmece', 'Küçükçekmece', 41.0, 28.78],
  ['maltepe', 'Maltepe', 40.935, 29.13],
  ['pendik', 'Pendik', 40.877, 29.235],
  ['sancaktepe', 'Sancaktepe', 41.002, 29.231],
  ['sariyer', 'Sarıyer', 41.168, 29.057],
  ['silivri', 'Silivri', 41.074, 28.246],
  ['sultanbeyli', 'Sultanbeyli', 40.966, 29.265],
  ['sultangazi', 'Sultangazi', 41.107, 28.868],
  ['sile', 'Şile', 41.176, 29.613],
  ['sisli', 'Şişli', 41.06, 28.987],
  ['tuzla', 'Tuzla', 40.816, 29.3],
  ['umraniye', 'Ümraniye', 41.016, 29.124],
  ['uskudar', 'Üsküdar', 41.023, 29.015],
  ['zeytinburnu', 'Zeytinburnu', 40.994, 28.904],
].map(([id, ad, lat, lng]) => ({
  id: id as string,
  ad: ad as string,
  pilot: id === 'kadikoy' || id === 'maltepe',
  merkez: { latitude: lat as number, longitude: lng as number },
}));

type Ham = [ad: string, lat: number, lng: number];

/** Kadıköy — 21 mahalle (İBB senaryo verisiyle aynı liste). Koordinatlar yaklaşık. */
const KADIKOY: Ham[] = [
  ['19 Mayıs', 40.983, 29.07],
  ['Acıbadem', 41.003, 29.047],
  ['Bostancı', 40.96, 29.095],
  ['Caddebostan', 40.97, 29.063],
  ['Caferağa', 40.987, 29.026],
  ['Dumlupınar', 40.997, 29.063],
  ['Eğitim', 40.99, 29.048],
  ['Erenköy', 40.973, 29.078],
  ['Fenerbahçe', 40.974, 29.04],
  ['Feneryolu', 40.978, 29.049],
  ['Fikirtepe', 40.995, 29.04],
  ['Göztepe', 40.977, 29.062],
  ['Hasanpaşa', 40.995, 29.033],
  ['Koşuyolu', 41.01, 29.035],
  ['Kozyatağı', 40.976, 29.095],
  ['Merdivenköy', 40.993, 29.069],
  ['Osmanağa', 40.991, 29.027],
  ['Rasimpaşa', 40.996, 29.023],
  ['Sahrayıcedit', 40.983, 29.086],
  ['Suadiye', 40.959, 29.08],
  ['Zühtüpaşa', 40.982, 29.038],
];

/** Maltepe — 18 mahalle (TÜİK/İBB adlarıyla). Koordinatlar yaklaşık. */
const MALTEPE: Ham[] = [
  ['Altayçeşme', 40.942, 29.11],
  ['Altıntepe', 40.951, 29.099],
  ['Aydınevler', 40.935, 29.112],
  ['Bağlarbaşı', 40.937, 29.13],
  ['Başıbüyük', 40.95, 29.145],
  ['Büyükbakkalköy', 40.96, 29.185],
  ['Cevizli', 40.915, 29.155],
  ['Çınar', 40.929, 29.145],
  ['Esenkent', 40.945, 29.153],
  ['Feyzullah', 40.929, 29.129],
  ['Fındıklı', 40.945, 29.135],
  ['Girne', 40.949, 29.118],
  ['Gülensu', 40.94, 29.16],
  ['Gülsuyu', 40.933, 29.162],
  ['İdealtepe', 40.945, 29.105],
  ['Küçükyalı Merkez', 40.942, 29.118],
  ['Yalı', 40.93, 29.135],
  ['Zümrütevler', 40.945, 29.14],
];

function slug(s: string) {
  return s
    .toLocaleLowerCase('tr')
    .replace(/ç/g, 'c')
    .replace(/ğ/g, 'g')
    .replace(/ı/g, 'i')
    .replace(/ö/g, 'o')
    .replace(/ş/g, 's')
    .replace(/ü/g, 'u')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/(^-|-$)/g, '');
}

function build(ilceId: string, list: Ham[]): Mahalle[] {
  return list.map(([ad, latitude, longitude]) => ({
    id: `${ilceId}-${slug(ad)}`,
    ilceId,
    ad,
    uavtKodu: null, // TODO: İBB/TÜİK birleşik tablodan gelecek
    merkez: { latitude, longitude },
  }));
}

export const MAHALLELER: Mahalle[] = [...build('kadikoy', KADIKOY), ...build('maltepe', MALTEPE)];

export const KONUM_KAYNAGI: VeriKaynagiBilgisi = {
  ad: 'Türkiye API v2',
  url: 'https://turkiyeapi.dev',
  aciklama:
    'prototip veri kaynağı olarak kullanılıyor. Bu hizmet resmi afet veya risk verisi sağlamaz.',
  surum: '2025',
  guncelleme: '2026-05-21',
};
