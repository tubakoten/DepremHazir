import type { HouseholdProfile, PetType } from '../types';

/**
 * DEMO hane çıkarıcı — basit kelime kuralları. Canlı AI kullanılmaz.
 * Gerçekte: backend /hane/cikar → llm/extract.py (qwen2.5:3b, hibrit mod).
 *
 * İlke (şema v2): tanı değil ihtiyaç, tahmin yok.
 * Emin olunmayan her alan null kalır → kontrol ekranında kullanıcıya sorulur.
 */
export const BOS_PROFIL: HouseholdProfile = {
  household_size: null,
  has_infant: null,
  has_child: null,
  has_elderly: null,
  has_occasional_members: null,
  pregnant: null,
  mobility_impaired: null,
  sensory_impaired: null,
  other_special_needs: null,
  takes_medication: null,
  power_or_treatment_dependent: null,
  special_diet: null,
  pets: null,
  floor: null,
};

const SAYI: Record<string, number> = {
  iki: 2,
  üç: 3,
  uc: 3,
  dört: 4,
  dort: 4,
  beş: 5,
  bes: 5,
  altı: 6,
  alti: 6,
  yedi: 7,
};

const has = (t: string, words: string[]) => words.some((w) => t.includes(w));

export function mockHaneCikar(metin: string): HouseholdProfile {
  const t = ' ' + metin.toLocaleLowerCase('tr') + ' ';
  const p: HouseholdProfile = { ...BOS_PROFIL };

  // Kişi sayısı — "4 kişiyiz", "dört kişiyiz". "4 kişilik" ve "5-6 kişi" sayılmaz.
  const belirsiz = /\d+\s*-\s*\d+\s*kişi|kalabalık|sanırım|galiba|herhalde|yaklaşık/.test(t);
  const rakam = t.match(/(\d+)\s*kişi(yiz|yız|iz|\b)/);
  const yazi = t.match(/(iki|üç|uc|dört|dort|beş|bes|altı|alti|yedi)\s*kişi(yiz|yız|iz)/);
  const yalniz = has(t, ['tek başıma', 'tek basima', 'yalnız yaşıyorum', 'yalniz yasiyorum']);
  if (!belirsiz) {
    if (rakam) p.household_size = Number(rakam[1]);
    else if (yazi) p.household_size = SAYI[yazi[1]];
    else if (yalniz) p.household_size = 1;
  }

  // Tek başına yaşayan: çocuk/bebek/yaşlı yok (hane tam listelenmiş)
  if (yalniz && !belirsiz) {
    p.has_infant = false;
    p.has_child = false;
    p.has_elderly = false;
  }

  if (has(t, ['bebek', 'aylık', 'aylik'])) p.has_infant = true;
  if (has(t, ['çocuğum', 'çocuk', 'cocuk', 'ilkokul', 'ortaokul', 'lise'])) p.has_child = true;
  if (has(t, ['dede', 'nine', 'babaanne', 'anneanne', 'yaşlı', 'yasli'])) p.has_elderly = true;
  if (has(t, ['hafta sonu', 'ara sıra', 'bazen kalıyor', 'zaman zaman'])) p.has_occasional_members = true;
  if (has(t, ['hamile', 'gebe'])) p.pregnant = true;
  if (has(t, ['tekerlekli sandalye', 'yürüyemiyor', 'baston', 'yürüteç', 'yatağa bağlı']))
    p.mobility_impaired = true;
  if (has(t, ['işitme', 'duyamıyor', 'görme', 'göremiyor', 'görmüyor'])) p.sensory_impaired = true;
  if (has(t, ['ilaç', 'ilac'])) p.takes_medication = true;
  if (has(t, ['oksijen', 'diyaliz', 'solunum cihazı'])) p.power_or_treatment_dependent = true;
  if (has(t, ['alerji', 'alerjisi', 'çölyak', 'glutensiz', 'laktozsuz'])) p.special_diet = true;

  // Kelime başında eşleştir: "Kalabalık" balık, "kuşku" kuş sayılmasın; ek alan hâlleri (köpeğim) de yakalansın.
  const pets: PetType[] = [];
  if (/\s(kedi|kedim)/.test(t)) pets.push('cat');
  if (/\s(köpe[kğ]|kope[kg])/.test(t)) pets.push('dog');
  if (/\s(kuş|kuşu|muhabbet kuşu)/.test(t) && !/\skuşku/.test(t)) pets.push('bird');
  if (/\s(balı[kğ]|akvaryum)/.test(t)) pets.push('fish');
  if (pets.length) p.pets = pets;
  else if (has(t, ['evcil hayvan yok', 'hayvanımız yok', 'hayvan yok'])) p.pets = [];

  const kat = t.match(/(\d+)\s*\.?\s*kat/) ?? t.match(/kat\s*(\d+)/);
  if (kat) p.floor = Number(kat[1]);
  else if (has(t, ['zemin kat', 'giriş kat'])) p.floor = 0;

  return p;
}
