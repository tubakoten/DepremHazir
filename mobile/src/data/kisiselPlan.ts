import type { HouseholdProfile } from './types';
import { http } from './http';

export type KisiselPlan = {
  riskSinifi: number | null;
  yontem: 'gemini' | 'karma' | 'yerel';
  bolumler: {
    baslik: string;
    maddeler: { metin: string; kaynakId: string; belge: string; sayfa: number }[];
  }[];
};

export async function planGetir(profil: HouseholdProfile, uavtKodu: string) {
  const plan = await http.post<KisiselPlan>('/plan', { profil, uavtKodu, onaylandi: true }, 16000);
  if (!Array.isArray(plan?.bolumler) || plan.bolumler.length !== 4 ||
      !plan.bolumler.every(b => b?.baslik && Array.isArray(b.maddeler) && b.maddeler.length &&
        b.maddeler.every(m => m?.metin && m.belge && m.kaynakId && Number.isInteger(m.sayfa) && m.sayfa > 0))) {
    throw new Error('Kaynaklı plan yüklenemedi.');
  }
  return plan;
}
