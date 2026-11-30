import { useCallback, useEffect, useState } from 'react';
import type { Coordinate } from '@/data/types';

/** İki nokta arası kuş uçuşu mesafe (metre). Gerçek yürüme rotası sonraki aşamada (OSMnx). */
export function mesafeMetre(a: Coordinate, b: Coordinate): number {
  const R = 6371000;
  const rad = (d: number) => (d * Math.PI) / 180;
  const dLat = rad(b.latitude - a.latitude);
  const dLng = rad(b.longitude - a.longitude);
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(rad(a.latitude)) * Math.cos(rad(b.latitude)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

export function mesafeYazi(m: number) {
  return m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1).replace('.', ',')} km`;
}

export function sayiYazi(n: number) {
  return n.toLocaleString('tr-TR');
}

export function basHarfler(adSoyad: string) {
  return adSoyad
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((s) => s[0]?.toLocaleUpperCase('tr') ?? '')
    .join('');
}

/** Basit async veri hook'u: { data, loading, error, reload } */
export function useAsync<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | undefined>(undefined);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const run = useCallback(fn, deps);

  const load = useCallback(() => {
    let iptal = false;
    setLoading(true);
    setError(null);
    run()
      .then((d) => !iptal && setData(d))
      .catch((e: unknown) => !iptal && setError(e instanceof Error ? e.message : 'Bir hata oluştu'))
      .finally(() => !iptal && setLoading(false));
    return () => {
      iptal = true;
    };
  }, [run]);

  useEffect(() => load(), [load]);

  return { data, loading, error, reload: load };
}

/* ---------------- Demo doğrulama ---------------- */

export const DEMO_SIFRE = 'Demo1234!';

export function epostaHatasi(e: string): string | null {
  const v = e.trim().toLocaleLowerCase('tr');
  if (!v) return 'E-posta girin.';
  if (!/^[^\s@]+@example\.com$/.test(v)) return 'Demo için yalnızca @example.com adresi kullanın.';
  return null;
}

export function sifreHatasi(s: string): string | null {
  if (s.length < 8) return 'Şifre en az 8 karakter olmalı.';
  if (!/[A-ZÇĞİÖŞÜ]/.test(s) || !/\d/.test(s)) return 'Şifrede büyük harf ve rakam olmalı.';
  return null;
}
