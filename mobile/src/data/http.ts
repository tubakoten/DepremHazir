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

/* ---------------- Çevrimdışı önbellek (#26) ---------------- */

const CACHE_PREFIX = 'dh-cache:';

/** Önbellek kaydı: v = veri, t = kaydedildiği an (ms). Eski sürümde kaydedilenlerde t yok. */
type Kayit<T> = { t: number | null; v: T };

function kaydiOku<T>(ham: string): Kayit<T> {
  const p = JSON.parse(ham) as unknown;
  if (p && typeof p === 'object' && !Array.isArray(p) && 't' in p && 'v' in p) return p as Kayit<T>;
  return { t: null, v: p as T }; // eski biçim: doğrudan veri
}

async function kaydet<T>(path: string, data: T) {
  await AsyncStorage.setItem(CACHE_PREFIX + path, JSON.stringify({ t: Date.now(), v: data }));
}

/**
 * Ekranların "şu an cihazdaki kayıt gösteriliyor" uyarısı için küçük bir yayın.
 * Bir GET ağdan alınamayıp önbellekten verilince açılır; ağdan bir GET başarılı olunca kapanır.
 */
export type CevrimdisiSinyal = {
  onbellektenGosteriliyor: boolean;
  /** Gösterilen kayıtların en eskisinin tarihi (ms); bilinmiyorsa null */
  enEskiKayit: number | null;
};

let sinyal: CevrimdisiSinyal = { onbellektenGosteriliyor: false, enEskiKayit: null };
const dinleyiciler = new Set<() => void>();

function yay(s: CevrimdisiSinyal) {
  sinyal = s;
  dinleyiciler.forEach((f) => f());
}

export const cevrimdisiSinyal = {
  al: () => sinyal,
  abone: (f: () => void) => {
    dinleyiciler.add(f);
    return () => {
      dinleyiciler.delete(f);
    };
  },
};

/**
 * Önce ağdan dener; başarılı cevabı tarihiyle cihaza yazar. Ağ yoksa son kaydı döndürür.
 * Kayıt da yoksa ne olduğunu açıkça söyleyen bir hata verir.
 */
export async function getWithOfflineCache<T>(path: string): Promise<T> {
  const key = CACHE_PREFIX + path;
  try {
    const data = await http.get<T>(path);
    kaydet(path, data).catch(() => {});
    if (sinyal.onbellektenGosteriliyor) yay({ onbellektenGosteriliyor: false, enEskiKayit: null });
    return data;
  } catch (e) {
    // Sunucu cevap verdiyse (ör. 404) önbelleğe düşme; hatayı göster
    if (e instanceof ApiError && e.status) throw e;
    const ham = await AsyncStorage.getItem(key).catch(() => null);
    if (ham) {
      const kayit = kaydiOku<T>(ham);
      const enEski =
        kayit.t === null
          ? sinyal.enEskiKayit
          : sinyal.enEskiKayit === null
            ? kayit.t
            : Math.min(sinyal.enEskiKayit, kayit.t);
      yay({ onbellektenGosteriliyor: true, enEskiKayit: enEski });
      return kayit.v;
    }
    throw new ApiError(
      'Sunucuya ulaşılamadı ve bu bilgi bu cihaza daha önce kaydedilmemiş. İnternete bağlıyken bir kez açılan bilgiler sonra internetsiz de görünür.',
    );
  }
}

/** Ağdan alıp cihaza yazar; ağ yoksa hata verir (önbelleğe düşmez). "Çevrimdışı için güncelle" bunu kullanır. */
export async function onbellegeAl(path: string): Promise<void> {
  const data = await http.get<unknown>(path);
  await kaydet(path, data);
  if (sinyal.onbellektenGosteriliyor) yay({ onbellektenGosteriliyor: false, enEskiKayit: null });
}

/** Oturum kapanınca: kayıtlı sunucu verisini siler (yollar kullanıcının mahallesini ele verir). */
export async function onbellegiTemizle(): Promise<void> {
  const anahtarlar = await AsyncStorage.getAllKeys();
  await AsyncStorage.multiRemove(anahtarlar.filter((k) => k.startsWith(CACHE_PREFIX)));
  yay({ onbellektenGosteriliyor: false, enEskiKayit: null });
}
