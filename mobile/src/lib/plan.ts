import type { ComponentProps } from 'react';
import type { Feather } from '@expo/vector-icons';
import type { HouseholdProfile, ToplanmaAlani } from '@/data/types';

type IconName = ComponentProps<typeof Feather>['name'];

/* ---------------- Afet çantası ---------------- */

export type CantaMalzemesi = { id: string; ad: string; not?: string; ozel?: boolean };

/** AFAD afet çantası önerilerinden temel 8 kalem. */
export const CANTA_TEMEL: CantaMalzemesi[] = [
  { id: 'su', ad: 'Su', not: 'Kişi başı günde en az 2 litre, 3 günlük' },
  { id: 'gida', ad: 'Uzun ömürlü yiyecek', not: 'Konserve, kuru gıda, bisküvi' },
  { id: 'fener', ad: 'El feneri ve yedek pil' },
  { id: 'duduk', ad: 'Düdük' },
  { id: 'ilkyardim', ad: 'İlk yardım malzemesi' },
  { id: 'belge', ad: 'Önemli belgelerin kopyaları', not: 'Su geçirmez poşette' },
  { id: 'battaniye', ad: 'Battaniye veya termal örtü' },
  { id: 'powerbank', ad: 'Dolu powerbank ve şarj kablosu' },
];

/** Hane profiline göre eklenen kalemler — kişiselleştirmenin görünür olduğu yer. */
export function cantaOzelEkler(p: HouseholdProfile | null): CantaMalzemesi[] {
  if (!p) return [];
  const ek: CantaMalzemesi[] = [];
  if (p.has_infant) ek.push({ id: 'bebek', ad: 'Bebek maması, bez ve ıslak mendil', ozel: true });
  if (p.has_child) ek.push({ id: 'cocuk', ad: 'Çocuk için atıştırmalık ve küçük oyuncak', ozel: true });
  if (p.takes_medication)
    ek.push({ id: 'ilac', ad: 'Düzenli kullanılan ilaçlar ve ilaç listesi', ozel: true });
  if (p.power_or_treatment_dependent)
    ek.push({ id: 'cihaz', ad: 'Cihaz için yedek güç / tedavi merkezi bilgisi', ozel: true });
  if (p.special_diet) ek.push({ id: 'diyet', ad: 'Özel diyete uygun yiyecekler', ozel: true });
  if (p.mobility_impaired || p.has_elderly)
    ek.push({ id: 'destek', ad: 'Yedek gözlük, baston veya yardımcı araçlar', ozel: true });
  if (p.pets?.length) ek.push({ id: 'evcil', ad: 'Evcil hayvan maması ve taşıma çantası', ozel: true });
  return ek;
}

/* ---------------- Hazırlık adımları ---------------- */

export type AdimId =
  | 'hane'
  | 'canta'
  | 'bulusma'
  | 'iletisim'
  | 'sabitleme'
  | 'vanalar'
  | 'belgeler'
  | 'tatbikat';

export type Adim = {
  id: AdimId;
  ust: string; // overline
  baslik: string;
  aciklama: string;
  sure: string;
  ikon: IconName;
  /** true ise kullanıcı elle işaretler; false ise durumdan hesaplanır. */
  elle: boolean;
};

export const ADIMLAR: Adim[] = [
  {
    id: 'hane',
    ust: 'Size özel hazırlık',
    baslik: 'Önce, hanenizi tanıyalım',
    aciklama: 'İhtiyaçlarınıza uygun bir plan oluşturalım.',
    sure: 'Yaklaşık 2 dakika',
    ikon: 'users',
    elle: false,
  },
  {
    id: 'canta',
    ust: 'Afet çantası',
    baslik: 'Çantanızı hazırlayın',
    aciklama: 'Listedeki malzemeleri tek tek işaretleyin.',
    sure: 'Yaklaşık 20 dakika',
    ikon: 'briefcase',
    elle: false,
  },
  {
    id: 'bulusma',
    ust: 'Buluşma noktası',
    baslik: 'Buluşma noktanızı seçin',
    aciklama: 'Hanece deprem sonrası buluşacağınız yeri belirleyin.',
    sure: 'Yaklaşık 3 dakika',
    ikon: 'map-pin',
    elle: false,
  },
  {
    id: 'iletisim',
    ust: 'İletişim',
    baslik: 'Aile iletişim planı yapın',
    aciklama: 'Şehir dışından bir yakınınızı ortak iletişim kişisi seçin.',
    sure: 'Yaklaşık 10 dakika',
    ikon: 'phone',
    elle: true,
  },
  {
    id: 'sabitleme',
    ust: 'Ev güvenliği',
    baslik: 'Ağır eşyaları sabitleyin',
    aciklama: 'Dolap, kitaplık ve beyaz eşyaları duvara sabitleyin.',
    sure: 'Bir hafta sonu',
    ikon: 'tool',
    elle: true,
  },
  {
    id: 'vanalar',
    ust: 'Ev güvenliği',
    baslik: 'Vanaların yerini öğrenin',
    aciklama: 'Gaz, su ve elektrik nasıl kapatılır, evdeki herkes bilsin.',
    sure: 'Yaklaşık 10 dakika',
    ikon: 'zap-off',
    elle: true,
  },
  {
    id: 'belgeler',
    ust: 'Belgeler',
    baslik: 'Önemli belgeleri yedekleyin',
    aciklama: 'Kimlik, tapu, sigorta kopyalarını çantaya ve buluta koyun.',
    sure: 'Yaklaşık 15 dakika',
    ikon: 'file-text',
    elle: true,
  },
  {
    id: 'tatbikat',
    ust: 'Tatbikat',
    baslik: 'Çök-kapan-tutun tatbikatı yapın',
    aciklama: 'Evdeki güvenli noktaları birlikte belirleyip deneyin.',
    sure: 'Yaklaşık 5 dakika',
    ikon: 'shield',
    elle: true,
  },
];

export type PlanDurumu = {
  household: HouseholdProfile | null;
  cantaIsaretli: Record<string, boolean>;
  bulusmaNoktasi: ToplanmaAlani | null;
  elleTamamlanan: Partial<Record<AdimId, boolean>>;
};

export function cantaKalemleri(household: HouseholdProfile | null) {
  return [...CANTA_TEMEL, ...cantaOzelEkler(household)];
}

export function adimTamamMi(id: AdimId, d: PlanDurumu): boolean {
  switch (id) {
    case 'hane':
      return d.household !== null;
    case 'canta': {
      const k = cantaKalemleri(d.household);
      return k.length > 0 && k.every((m) => d.cantaIsaretli[m.id]);
    }
    case 'bulusma':
      return d.bulusmaNoktasi !== null;
    default:
      return !!d.elleTamamlanan[id];
  }
}

export function planOzeti(d: PlanDurumu) {
  const durumlar = ADIMLAR.map((a) => ({ ...a, tamam: adimTamamMi(a.id, d) }));
  const tamamSayisi = durumlar.filter((a) => a.tamam).length;
  return {
    adimlar: durumlar,
    tamamSayisi,
    yuzde: Math.round((tamamSayisi / ADIMLAR.length) * 100),
    siradaki: durumlar.find((a) => !a.tamam) ?? null,
  };
}
