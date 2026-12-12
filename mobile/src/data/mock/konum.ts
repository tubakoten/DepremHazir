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

/** Kadıköy — 21 mahalle. Koordinatlar: OSM poligonlarının ağırlık merkezi (data/processed/mahalle_sinirlari_pilot.geojson). */
const KADIKOY: Ham[] = [
  ['19 Mayıs', 40.9748, 29.0888],
  ['Acıbadem', 41.0018, 29.0391],
  ['Bostancı', 40.9582, 29.0968],
  ['Caddebostan', 40.967, 29.0629],
  ['Caferağa', 40.9851, 29.0248],
  ['Dumlupınar', 40.9931, 29.0596],
  ['Eğitim', 40.989, 29.0491],
  ['Erenköy', 40.9722, 29.0759],
  ['Fenerbahçe', 40.9735, 29.0431],
  ['Feneryolu', 40.9822, 29.0489],
  ['Fikirtepe', 40.9941, 29.0513],
  ['Göztepe', 40.9774, 29.0627],
  ['Hasanpaşa', 40.9968, 29.0442],
  ['Koşuyolu', 41.0069, 29.0351],
  ['Kozyatağı', 40.9681, 29.0957],
  ['Merdivenköy', 40.9873, 29.0693],
  ['Osmanağa', 40.9893, 29.0303],
  ['Rasimpaşa', 40.997, 29.0261],
  ['Sahrayıcedit', 40.9832, 29.0832],
  ['Suadiye', 40.961, 29.0813],
  ['Zühtüpaşa', 40.9863, 29.0382],
];

/** Maltepe — 18 mahalle (TÜİK/İBB adlarıyla). Koordinatlar: OSM poligonlarının ağırlık merkezi. */
const MALTEPE: Ham[] = [
  ['Altayçeşme', 40.935, 29.1309],
  ['Altıntepe', 40.9537, 29.1053],
  ['Aydınevler', 40.9514, 29.1254],
  ['Bağlarbaşı', 40.9265, 29.1395],
  ['Başıbüyük', 40.9594, 29.149],
  ['Büyükbakkalköy', 40.9509, 29.1889],
  ['Cevizli', 40.9189, 29.1533],
  ['Çınar', 40.9442, 29.1145],
  ['Esenkent', 40.9279, 29.1669],
  ['Feyzullah', 40.9303, 29.1246],
  ['Fındıklı', 40.97, 29.1325],
  ['Girne', 40.9418, 29.1383],
  ['Gülensu', 40.938, 29.1626],
  ['Gülsuyu', 40.9296, 29.1588],
  ['İdealtepe', 40.9395, 29.1191],
  ['Küçükyalı Merkez', 40.9488, 29.1095],
  ['Yalı', 40.9197, 29.1301],
  ['Zümrütevler', 40.9405, 29.1533],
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
