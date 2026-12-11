import AsyncStorage from '@react-native-async-storage/async-storage';
import { API_URL } from './config';

export class ApiError extends Error {
  constructor(
    message: string,
    public status?: number,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit, timeoutMs = 12000): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
      signal: controller.signal,
    });
    if (!res.ok) {
      // FastAPI hataları { detail: "..." } döner; kullanıcıya o mesajı gösterelim
      const body = (await res.json().catch(() => null)) as { detail?: unknown } | null;
      const mesaj = typeof body?.detail === 'string' ? body.detail : `Sunucu hatası (${res.status})`;
      throw new ApiError(mesaj, res.status);
    }
    return (await res.json()) as T;
  } catch (e) {
    if (e instanceof ApiError) throw e;
    throw new ApiError('Sunucuya ulaşılamadı. İnternet bağlantınızı kontrol edin.');
  } finally {
    clearTimeout(timeout);
  }
}

export const http = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body: unknown, timeoutMs?: number) =>
    request<T>(path, { method: 'POST', body: JSON.stringify(body) }, timeoutMs),
};

const CACHE_PREFIX = 'dh-cache:';

/**
 * Önce ağdan dener; başarılı cevabı cihaza yazar. Ağ yoksa son kaydı döndürür.
 * ("Başarıyla alınan konum verileri çevrimdışı kullanım için bu cihazda önbelleğe alınır.")
 */
export async function getWithOfflineCache<T>(path: string): Promise<T> {
  const key = CACHE_PREFIX + path;
  try {
    const data = await http.get<T>(path);
    AsyncStorage.setItem(key, JSON.stringify(data)).catch(() => {});
    return data;
  } catch (e) {
    // Sunucu cevap verdiyse (ör. 404) önbelleğe düşme; hatayı göster
    if (e instanceof ApiError && e.status) throw e;
    const cached = await AsyncStorage.getItem(key).catch(() => null);
    if (cached) return JSON.parse(cached) as T;
    throw e;
  }
}
