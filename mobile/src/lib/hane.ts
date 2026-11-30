import type { HouseholdBooleanField, HouseholdProfile, PetType } from '@/data/types';

/** Kontrol ekranında gösterilecek evet/hayır alanları ve soruları. */
export const HANE_SORULARI: { alan: HouseholdBooleanField; etiket: string; soru: string }[] = [
  { alan: 'has_infant', etiket: 'Bebek (0–2 yaş)', soru: 'Hanenizde 0–2 yaş arası bebek var mı?' },
  { alan: 'has_child', etiket: 'Çocuk (3–17 yaş)', soru: 'Hanenizde 3–17 yaş arası çocuk var mı?' },
  { alan: 'has_elderly', etiket: '65 yaş üstü', soru: 'Hanenizde 65 yaş üstü biri var mı?' },
  {
    alan: 'has_occasional_members',
    etiket: 'Ara sıra kalan biri',
    soru: 'Evde ara sıra kalan biri var mı?',
  },
  { alan: 'pregnant', etiket: 'Hamilelik', soru: 'Hanenizde hamile biri var mı?' },
  {
    alan: 'mobility_impaired',
    etiket: 'Hareket desteği',
    soru: 'Yürümekte veya merdiven inmekte desteğe ihtiyaç duyan biri var mı?',
  },
  {
    alan: 'sensory_impaired',
    etiket: 'İşitme / görme desteği',
    soru: 'İşitme veya görme desteğine ihtiyaç duyan biri var mı?',
  },
  {
    alan: 'other_special_needs',
    etiket: 'Diğer özel ihtiyaç',
    soru: 'Afet anında ek desteğe ihtiyaç duyabilecek başka biri var mı?',
  },
  {
    alan: 'takes_medication',
    etiket: 'Düzenli ilaç',
    soru: 'Düzenli veya ara sıra ilaç kullanan biri var mı?',
  },
  {
    alan: 'power_or_treatment_dependent',
    etiket: 'Cihaza / tedaviye bağlılık',
    soru: 'Elektrikli cihaza (ör. oksijen) veya düzenli tedaviye (ör. diyaliz) bağlı biri var mı?',
  },
  {
    alan: 'special_diet',
    etiket: 'Özel beslenme',
    soru: 'Gıda alerjisi veya özel beslenme ihtiyacı olan biri var mı?',
  },
];

export const PET_ETIKET: Record<PetType, string> = {
  cat: 'Kedi',
  dog: 'Köpek',
  bird: 'Kuş',
  fish: 'Balık',
  other: 'Diğer',
};

/** Kullanıcıya sorulması gereken (null) alan sayısı. */
export function eksikAlanSayisi(p: HouseholdProfile) {
  let n = HANE_SORULARI.filter((s) => p[s.alan] === null).length;
  if (p.household_size === null) n++;
  if (p.pets === null) n++;
  return n;
}

export function haneOzetMetni(p: HouseholdProfile): string {
  const parcalar: string[] = [];
  if (p.household_size) parcalar.push(`${p.household_size} kişi`);
  HANE_SORULARI.forEach((s) => {
    if (p[s.alan]) parcalar.push(s.etiket.toLocaleLowerCase('tr'));
  });
  if (p.pets?.length) parcalar.push(p.pets.map((x) => PET_ETIKET[x].toLocaleLowerCase('tr')).join(', '));
  return parcalar.length ? parcalar.join(' · ') : 'Özel ihtiyaç belirtilmedi';
}
