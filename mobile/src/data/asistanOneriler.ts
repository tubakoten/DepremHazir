import type { HouseholdProfile } from './types';

/**
 * Asistan ekranındaki hazır sorular ve cevap altındaki "uygulamada aç" düğmesi.
 *
 * Hazır sorular, backend'deki konu sözlüğünden geçtiği denenmiş sorulardır
 * (yeni soru eklerken telefonda bir kez sorup cevap geldiğini kontrol edin).
 * Hane profiline göre en başa kişisel sorular eklenir; sağlık ayrıntısı
 * soruya yazılmaz, yalnızca bebek / çocuk / evcil hayvan gibi genel adlar.
 */
export const GENEL_SORULAR = [
  'Deprem çantasına ne koymalıyım?',
  'Deprem anında ne yapmalıyım?',
  'Evde neleri sabitlemeliyim?',
  'Buluşma noktasını nasıl seçerim?',
  'Toplanma alanımı nereden öğrenirim?',
  'Artçı deprem varken hasarlı binaya girebilir miyim?',
];

export function onerilenSorular(hane: HouseholdProfile | null, sorulanlar: string[] = []): string[] {
  const kisisel: string[] = [];
  if (hane?.has_infant) kisisel.push('Bebeğim var, çantaya ne eklemeliyim?');
  if (hane?.has_child) kisisel.push('Çocuğum için çantaya ne eklemeliyim?');
  if (hane?.pets?.length) kisisel.push('Evcil hayvanım için çantaya ne koymalıyım?');
  const sorulan = new Set(sorulanlar.map((s) => s.trim().toLocaleLowerCase('tr')));
  return [...kisisel, ...GENEL_SORULAR].filter((s) => !sorulan.has(s.toLocaleLowerCase('tr')));
}

export type AsistanEylemi = { etiket: string; hedef: '/harita' | '/hazirlik' };

/**
 * Cevap uygulamanın kendi özelliğiyle ilgiliyse kullanıcıyı oraya yönlendir
 * (ör. "toplanma alanını e-Devlet'ten sorgulayın" yerine Harita sekmesi).
 * Yalnız kullanıcının sorusuna bakılır: cevaptaki tek bir kelime yüzünden
 * ilgisiz düğme çıkmasın.
 */
export function asistanEylemi(soru: string): AsistanEylemi | null {
  const q = soru.toLocaleLowerCase('tr');
  if (/toplanma|buluş|bulus/.test(q)) return { etiket: 'Haritada en yakın toplanma alanını gör', hedef: '/harita' };
  if (/çanta|canta/.test(q)) return { etiket: 'Afet çantası listemi aç', hedef: '/hazirlik' };
  if (/sabitle/.test(q)) return { etiket: 'Hazırlık planımda gör', hedef: '/hazirlik' };
  return null;
}
