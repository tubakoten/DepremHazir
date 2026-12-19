import { useState } from 'react';
import { View } from 'react-native';

import { planGetir, type KisiselPlan } from '@/data/kisiselPlan';
import type { HouseholdProfile } from '@/data/types';
import { colors, spacing } from '@/theme';
import { AppText } from './AppText';
import { Button } from './Button';
import { Card } from './Card';

export function KisiselPlanKartlari({ profil, kod }: { profil: HouseholdProfile; kod: string }) {
  const [plan, setPlan] = useState<KisiselPlan>();
  const [bekle, setBekle] = useState(false);
  const [hata, setHata] = useState(false);
  async function getir() {
    setBekle(true);
    setHata(false);
    try {
      setPlan(await planGetir(profil, kod));
    } catch {
      setHata(true);
    } finally {
      setBekle(false);
    }
  }

  if (!plan) {
    return (
      <Card style={{ marginBottom: spacing.md }}>
        <AppText variant="h3">Haneme özel AFAD planı</AppText>
        <AppText variant="bodySm" color={colors.textMuted} style={{ marginVertical: spacing.sm }}>
          Onaylı hane profiliniz ve mahalle kodunuz plan için uygulama sunucusuna gönderilir.
          Gemini yalnızca genel AFAD metinlerini ve öneri seçeneklerini alır.
        </AppText>
        {hata && (
          <AppText variant="bodySm">
            Plan alınamadı. Bağlantınızı kontrol edin. Hazırlık takibini kullanmaya devam edebilirsiniz.
          </AppText>
        )}
        <Button title={hata ? 'Tekrar dene' : 'Kişisel planımı oluştur'} onPress={getir}
          loading={bekle} disabled={bekle} />
      </Card>
    );
  }

  return (
    <View>
      <AppText variant="bodySm" color={colors.textMuted} style={{ marginBottom: spacing.md }}>
        {plan.yontem === 'yerel' ? 'AFAD kaynaklarından yerel plan.' : 'AFAD kaynaklı, Gemini destekli plan.'}
        {plan.riskSinifi && plan.riskSinifi >= 4
          ? ' Mahallenizin göreli risk sınıfına göre ev içi güvenlik adımları önce gösteriliyor.'
          : null}
      </AppText>
      {plan.bolumler.map(b => (
        <Card key={b.baslik} style={{ marginBottom: spacing.md }}>
          <AppText variant="h3">{b.baslik}</AppText>
          {b.maddeler.map((m, i) => (
            <View key={m.kaynakId + i} style={{ marginTop: spacing.sm }}>
              <AppText variant="body">{m.metin}</AppText>
              <AppText variant="caption" color={colors.primary}>[{m.belge}, s. {m.sayfa}]</AppText>
            </View>
          ))}
        </Card>
      ))}
    </View>
  );
}
