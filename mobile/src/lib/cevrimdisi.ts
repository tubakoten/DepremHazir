import { useSyncExternalStore } from 'react';
import { cevrimdisiSinyal, type CevrimdisiSinyal } from '@/data/http';

/**
 * Ekran sunucuya ulaşamayıp cihazdaki kaydı mı gösteriyor? (#26)
 * Bir GET önbellekten verilince true olur, ağdan bir GET başarılı olunca false'a döner.
 */
export function useCevrimdisi(): CevrimdisiSinyal {
  return useSyncExternalStore(cevrimdisiSinyal.abone, cevrimdisiSinyal.al, cevrimdisiSinyal.al);
}

/** "15 Ara 16:55" */
export function tarihYazi(t: number | string): string {
  return new Date(t).toLocaleString('tr-TR', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
}
