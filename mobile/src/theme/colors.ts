/**
 * DepremHazır renk paleti — Figma ekranlarından alındı.
 * Ekranlarda doğrudan hex yazmayın; buradan import edin.
 */
export const colors = {
  // Zeminler
  background: '#F3F5F2', // uygulama arka planı (kırık beyaz, hafif yeşil)
  surface: '#FFFFFF', // kartlar, inputlar
  surfaceMint: '#E6F0EA', // hero kartı, şehir kartı
  surfaceInfo: '#ECF1F5', // bilgi kutusu (Demo analiz)
  surfaceDisabled: '#EEF2F6', // pasif select

  // Marka
  primary: '#3A7F78', // ana buton, vurgu metni
  primaryPressed: '#2F6B65',
  primarySoft: '#DCEBE3', // DEMO rozeti, chip zemini
  primaryOnSoft: '#2F6B5E', // rozet yazısı
  mint: '#CDEBDC', // koyu kart üzerindeki açık buton
  navy: '#1F3349', // başlıklar, koyu kart
  navySoft: '#2B4560', // koyu kart içi halka

  // Metin
  text: '#1E2E45',
  textMuted: '#5B6675',
  textSubtle: '#8A94A3',
  textOnDark: '#FFFFFF',
  textOnDarkMuted: '#C9D3DE',

  // Çizgi / durum
  border: '#DDE3E0',
  borderStrong: '#C9D2CE',
  disabled: '#97A3B8',
  danger: '#C4473A',
  warning: '#D9912B',

  // İkon kutuları
  iconBlueBg: '#E8EEF6',
  iconBlue: '#4A6A9A',
  iconMintBg: '#DCEBE3',

  // Risk sınıfları (1 = en düşük, 5 = en yüksek). Yöntem netleşince eşikler backend'de.
  risk: {
    1: '#5E9E7E',
    2: '#9DBF6A',
    3: '#E2B33D',
    4: '#E07B39',
    5: '#C4473A',
  } as Record<1 | 2 | 3 | 4 | 5, string>,
} as const;

export type ColorName = keyof typeof colors;
