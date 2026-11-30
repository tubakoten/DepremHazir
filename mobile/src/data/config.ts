/**
 * Veri kaynağı seçimi. .env dosyasında:
 *   EXPO_PUBLIC_DATA_SOURCE=mock | api
 *   EXPO_PUBLIC_API_URL=http://<bilgisayar-ip>:8000
 * Değiştirdikten sonra Expo'yu `npx expo start -c` ile yeniden başlatın.
 */
export type DataSource = 'mock' | 'api';

export const DATA_SOURCE: DataSource =
  process.env.EXPO_PUBLIC_DATA_SOURCE === 'api' ? 'api' : 'mock';

export const API_URL = (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000').replace(/\/$/, '');

/** Mock modunda gerçek ağ gecikmesini taklit eder (yükleniyor durumlarını görmek için). */
export const MOCK_DELAY_MS = 350;
