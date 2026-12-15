import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { cevrimdisiHazirla } from '@/data/repositories';
import { onbellegiTemizle } from '@/data/http';
import type { HouseholdProfile, Ilce, Mahalle, ToplanmaAlani } from '@/data/types';
import { cantaKalemleri, planOzeti, type AdimId } from '@/lib/plan';

/**
 * Uygulama durumu — "DEMO HESAP · VERİLER BU CİHAZDA" (#26):
 *  - Kullanıcının kendi verisi (hesap adı, mahalle, hane profili, buluşma noktası, çanta/plan işaretleri)
 *    her değişiklikte cihaza (AsyncStorage) yazılır; uygulama kapanıp açılınca geri gelir.
 *    Sunucuya gönderilmez. Oturumu kapatınca cihazdan da silinir.
 *  - Onaylanmamış hane taslağı ve kullanıcı konumu kaydedilmez.
 *  - Sunucu verisi (risk kartı, toplanma alanları, sınırlar) ayrıca önbellekte (data/http.ts);
 *    cevrimdisiGuncelle() bunu seçili mahalle için önceden indirir.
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

/** Hangi mahallenin sunucu verisi, ne zaman çevrimdışı kullanım için indirildi */
export type CevrimdisiKayit = { mahalleId: string; tarih: string } | null;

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
  cevrimdisi: CevrimdisiKayit;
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
  cevrimdisi: null,
};

/** Biçim değişirse sürümü artırın; eski kayıt okunmaz, kullanıcı baştan başlar. */
const KAYIT_ANAHTARI = 'dh-durum:v1';

async function kayittanOku(): Promise<State> {
  try {
    const ham = await AsyncStorage.getItem(KAYIT_ANAHTARI);
    if (!ham) return BASLANGIC;
    const p = JSON.parse(ham) as Partial<State> | null;
    if (!p || typeof p !== 'object') return BASLANGIC;
    return { ...BASLANGIC, ...p, taslakHane: null };
  } catch {
    return BASLANGIC; // bozuk kayıt: uygulama çökmesin, baştan başlasın
  }
}

function kayda(s: State) {
  const kalici: Partial<State> = { ...s, taslakHane: null }; // onaylanmamış taslak kaydedilmez
  AsyncStorage.setItem(KAYIT_ANAHTARI, JSON.stringify(kalici)).catch(() => {});
}

function useAppStateValue() {
  const [s, set] = useState<State>(BASLANGIC);
  const [yuklendi, setYuklendi] = useState(false);
  const [guncelleniyor, setGuncelleniyor] = useState(false);
  const [guncellemeHatasi, setGuncellemeHatasi] = useState<string | null>(null);

  // Async işlerde güncel duruma bakmak için
  const sRef = useRef(s);
  sRef.current = s;

  // Açılışta cihazdaki kaydı yükle
  useEffect(() => {
    let iptal = false;
    kayittanOku().then((k) => {
      if (iptal) return;
      set(k);
      setYuklendi(true);
    });
    return () => {
      iptal = true;
    };
  }, []);

  // Her değişiklikte cihaza yaz (yükleme bitmeden yazma: boş durum kaydı ezmesin)
  useEffect(() => {
    if (yuklendi) kayda(s);
  }, [s, yuklendi]);

  /** Seçili mahallenin sunucu verisini çevrimdışı kullanım için şimdi indirir. */
  const cevrimdisiGuncelle = useCallback(async () => {
    const { ilce, mahalle } = sRef.current;
    if (!ilce || !mahalle) return;
    setGuncelleniyor(true);
    setGuncellemeHatasi(null);
    try {
      await cevrimdisiHazirla(ilce, mahalle);
      // Bu arada mahalle değiştiyse eskisinin tarihini yeni mahalleye yazma
      if (sRef.current.mahalle?.id === mahalle.id) {
        set((p) => ({ ...p, cevrimdisi: { mahalleId: mahalle.id, tarih: new Date().toISOString() } }));
      }
    } catch (e) {
      setGuncellemeHatasi(e instanceof Error ? e.message : 'Kaydedilemedi.');
    } finally {
      setGuncelleniyor(false);
    }
  }, []);

  // Kurulum bitince ve mahalle değişince kendiliğinden indir; her açılışta bir kez de tazelemeyi dene
  const acilistaDenendi = useRef(false);
  useEffect(() => {
    if (!yuklendi || !s.kurulumTamam || !s.mahalle) return;
    const buMahalleKayitli = s.cevrimdisi?.mahalleId === s.mahalle.id;
    if (!buMahalleKayitli || !acilistaDenendi.current) {
      acilistaDenendi.current = true;
      cevrimdisiGuncelle();
    }
  }, [yuklendi, s.kurulumTamam, s.mahalle, s.cevrimdisi, cevrimdisiGuncelle]);

  const actions = useMemo(
    () => ({
      kayitOl: (k: Kullanici) => set({ ...BASLANGIC, kullanici: k }),
      /** Demo giriş: kayıtlı hesap aranmaz. Bu cihazda aynı e-postayla kayıt varsa o kullanılır. */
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
      /** Oturumu kapatır ve bu cihazdaki tüm kaydı (kullanıcı verisi + sunucu önbelleği) siler. */
      cikisYap: () => {
        set(BASLANGIC);
        AsyncStorage.removeItem(KAYIT_ANAHTARI).catch(() => {});
        onbellegiTemizle().catch(() => {});
        acilistaDenendi.current = false;
      },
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

  return {
    ...s,
    ...actions,
    yuklendi,
    plan,
    canta,
    cevrimdisiGuncelle,
    cevrimdisiDurumu: { guncelleniyor, hata: guncellemeHatasi },
  };
}

type AppStateValue = ReturnType<typeof useAppStateValue>;
const Ctx = createContext<AppStateValue | null>(null);

export function AppStateProvider({ children }: { children: ReactNode }) {
  const value = useAppStateValue();
  // Kayıt okunmadan ekran çizme: yoksa önce "giriş yapılmamış" sanılıp karşılamaya yönlenir
  if (!value.yuklendi) return null;
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useApp() {
  const v = useContext(Ctx);
  if (!v) throw new Error('useApp, AppStateProvider içinde kullanılmalı');
  return v;
}
