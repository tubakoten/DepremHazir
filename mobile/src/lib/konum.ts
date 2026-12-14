import { useCallback, useRef, useState } from 'react';
import { Linking } from 'react-native';
import * as Location from 'expo-location';
import type { Coordinate } from '@/data/types';

/**
 * Kullanıcının o anki konumu (yalnızca ön plan, "uygulamayı kullanırken" izni).
 *
 * İlkeler:
 *  - İzin uygulama açılışında değil, kullanıcı "Konumuma göre"ye dokununca istenir (bağlam içinde izin).
 *  - Konum yalnızca bu ekranın belleğinde tutulur; AppState'e, AsyncStorage'a yazılmaz.
 *  - Backend'e POST gövdesiyle gider (URL'ye / erişim kaydına girmez), orada da saklanmaz.
 */

export type KonumDurumu =
  | { durum: 'bos' }
  | { durum: 'aliniyor' }
  | { durum: 'hazir'; konum: Coordinate; dogrulukM: number | null }
  /** ayarlardanAc: sistem bir daha sormayacak (iOS'ta ilk retten sonra); kullanıcı Ayarlar'dan açmalı */
  | { durum: 'izin-yok'; ayarlardanAc: boolean }
  | { durum: 'kapali' }
  | { durum: 'hata'; mesaj: string };

/** Konum bu süreyi aşarsa hata göster (kapalı alanda GPS uzun sürebilir). */
const ZAMAN_ASIMI_MS = 15000;
/** Son bilinen konum bu kadar yeniyse ve bu kadar doğruysa beklemeden onu kullan. */
const SON_KONUM_EN_ESKI_MS = 60_000;
const SON_KONUM_DOGRULUK_M = 100;

export function useKullaniciKonumu() {
  const [s, setS] = useState<KonumDurumu>({ durum: 'bos' });
  // Kullanıcı istek sürerken "Mahalleme göre"ye dönerse geç gelen sonuç durumu ezmesin
  const istekNo = useRef(0);

  const iste = useCallback(async () => {
    const no = ++istekNo.current;
    const guncelle = (d: KonumDurumu) => no === istekNo.current && setS(d);
    guncelle({ durum: 'aliniyor' });
    try {
      if (!(await Location.hasServicesEnabledAsync())) return guncelle({ durum: 'kapali' });

      const izin = await Location.requestForegroundPermissionsAsync();
      if (!izin.granted) return guncelle({ durum: 'izin-yok', ayarlardanAc: !izin.canAskAgain });

      const konum =
        (await Location.getLastKnownPositionAsync({
          maxAge: SON_KONUM_EN_ESKI_MS,
          requiredAccuracy: SON_KONUM_DOGRULUK_M,
        })) ??
        (await Promise.race([
          Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced }),
          new Promise<never>((_, reject) =>
            setTimeout(() => reject(new Error('zaman-asimi')), ZAMAN_ASIMI_MS),
          ),
        ]));

      guncelle({
        durum: 'hazir',
        konum: { latitude: konum.coords.latitude, longitude: konum.coords.longitude },
        dogrulukM: konum.coords.accuracy ?? null,
      });
    } catch (e) {
      guncelle({
        durum: 'hata',
        mesaj:
          e instanceof Error && e.message === 'zaman-asimi'
            ? 'Konum zamanında alınamadı. Açık alanda ya da pencere kenarında tekrar deneyin.'
            : 'Konum alınamadı. Tekrar deneyin.',
      });
    }
  }, []);

  /** Konumu bellekten de siler; ekran mahalle merkezine göre sıralamaya döner. */
  const birak = useCallback(() => {
    istekNo.current++;
    setS({ durum: 'bos' });
  }, []);

  return { ...s, iste, birak, ayarlariAc: () => Linking.openSettings() };
}
