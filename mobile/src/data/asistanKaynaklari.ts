import type { AsistanCevap } from './types';

// Parça kimliklerini API yanıtında koru. Ekranda her belge ve sayfayı bir kez göster.
export function gorunenKaynaklar(kaynaklar: AsistanCevap['kaynaklar']) {
  const satirlar = new Map<string, (typeof kaynaklar)[number]>();
  for (const k of kaynaklar) {
    const anahtar = JSON.stringify([k.kurum, k.baslik, k.sayfa, k.url?.split('#')[0]]);
    if (!satirlar.has(anahtar)) satirlar.set(anahtar, k);
  }
  return Array.from(satirlar.values());
}
