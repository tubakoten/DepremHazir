import { createContext, useContext, useMemo, useState, type ReactNode } from 'react';
import type { HouseholdProfile, Ilce, Mahalle, ToplanmaAlani } from '@/data/types';
import { cantaKalemleri, planOzeti, type AdimId } from '@/lib/plan';

/**
 * Uygulama durumu — "DEMO · YALNIZCA BU OTURUM":
 * Her şey bellekte tutulur; uygulama kapanınca/yenilenince silinir. Sunucuya veri gönderilmez.
 * Gerçek hesap sistemi gelince burası auth + backend senkronizasyonuna bağlanacak.
 */

export type Kullanici = { adSoyad: string; eposta: string };

/** Kontrol ekranına taşınan, henüz onaylanmamış hane profili */
export type HaneTaslagi = {
  profil: HouseholdProfile;
  uyarilar: string[];
  /** 'model': metinden çıkarıldı · 'form': yapay zekâ olmadan elle doldurulacak */
  kaynak: 'model' | 'form';
};

type State = {
  kullanici: Kullanici | null;
  ilce: Ilce | null;
  mahalle: Mahalle | null;
  household: HouseholdProfile | null;
  taslakHane: HaneTaslagi | null;
  kurulumTamam: boolean;
  cantaIsaretli: Record<string, boolean>;
  bulusmaNoktasi: ToplanmaAlani | null;
  elleTamamlanan: Partial<Record<AdimId, boolean>>;
};

const BASLANGIC: State = {
  kullanici: null,
  ilce: null,
  mahalle: null,
  household: null,
  taslakHane: null,
  kurulumTamam: false,
  cantaIsaretli: {},
  bulusmaNoktasi: null,
  elleTamamlanan: {},
};

function useAppStateValue() {
  const [s, set] = useState<State>(BASLANGIC);

  const actions = useMemo(
    () => ({
      kayitOl: (k: Kullanici) => set({ ...BASLANGIC, kullanici: k }),
      /** Demo giriş: kayıtlı hesap aranmaz. Aynı oturumda kayıt olunduysa o ad kullanılır. */
      girisYap: (eposta: string) =>
        set((p) => {
          const ayni = p.kullanici?.eposta === eposta;
          const ad = eposta.split('@')[0] ?? 'Demo';
          return ayni
            ? p
            : {
                ...BASLANGIC,
                kullanici: { adSoyad: ad.charAt(0).toLocaleUpperCase('tr') + ad.slice(1), eposta },
              };
        }),
      cikisYap: () => set(BASLANGIC),
      konumSec: (ilce: Ilce, mahalle: Mahalle) =>
        set((p) => ({
          ...p,
          ilce,
          mahalle,
          // mahalle değişince eski buluşma noktası geçersiz
          bulusmaNoktasi: p.mahalle?.id === mahalle.id ? p.bulusmaNoktasi : null,
        })),
      taslakKaydet: (t: HaneTaslagi) => set((p) => ({ ...p, taslakHane: t })),
      haneOnayla: (h: HouseholdProfile) => set((p) => ({ ...p, household: h, taslakHane: null })),
      kurulumuBitir: () => set((p) => ({ ...p, kurulumTamam: true })),
      cantaToggle: (id: string) =>
        set((p) => ({ ...p, cantaIsaretli: { ...p.cantaIsaretli, [id]: !p.cantaIsaretli[id] } })),
      adimToggle: (id: AdimId) =>
        set((p) => ({ ...p, elleTamamlanan: { ...p.elleTamamlanan, [id]: !p.elleTamamlanan[id] } })),
      bulusmaSec: (t: ToplanmaAlani | null) => set((p) => ({ ...p, bulusmaNoktasi: t })),
    }),
    [],
  );

  const plan = useMemo(() => planOzeti(s), [s]);
  const canta = useMemo(() => {
    const kalemler = cantaKalemleri(s.household);
    return { kalemler, hazir: kalemler.filter((k) => s.cantaIsaretli[k.id]).length };
  }, [s.household, s.cantaIsaretli]);

  return { ...s, ...actions, plan, canta };
}

type AppStateValue = ReturnType<typeof useAppStateValue>;
const Ctx = createContext<AppStateValue | null>(null);

export function AppStateProvider({ children }: { children: ReactNode }) {
  const value = useAppStateValue();
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useApp() {
  const v = useContext(Ctx);
  if (!v) throw new Error('useApp, AppStateProvider içinde kullanılmalı');
  return v;
}
