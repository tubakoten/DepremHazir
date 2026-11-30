import { ActivityIndicator, StyleSheet, View } from 'react-native';
import type { MahalleRisk, RiskSinifi } from '@/data/types';
import { sayiYazi } from '@/lib/utils';
import { colors, radius, spacing } from '@/theme';
import { AppText } from './AppText';
import { Badge } from './Badge';
import { Card } from './Card';

export const RISK_ETIKET: Record<RiskSinifi, string> = {
  1: 'Çok düşük',
  2: 'Düşük',
  3: 'Orta',
  4: 'Yüksek',
  5: 'Çok yüksek',
};

type Props = {
  mahalleAdi: string;
  risk?: MahalleRisk;
  loading?: boolean;
  error?: string | null;
};

/**
 * Mahalle risk kartı. Veri RiskRepository'den gelir (şimdi mock, sonra İBB/TÜİK).
 * Sınıf eşikleri ve hesap yöntemi backend'de belgelenecek; kart yalnızca gösterir.
 */
export function RiskCard({ mahalleAdi, risk, loading, error }: Props) {
  if (loading || error || !risk) {
    return (
      <Card style={styles.center}>
        {loading ? (
          <ActivityIndicator color={colors.primary} />
        ) : (
          <AppText variant="bodySm" color={colors.danger}>
            {error ?? 'Risk verisi bulunamadı.'}
          </AppText>
        )}
      </Card>
    );
  }

  const g = risk.gostergeler;
  const renk = colors.risk[risk.riskSinifi];
  const agirToplam = g.cokAgirHasarliBina + g.agirHasarliBina;

  return (
    <Card>
      <View style={styles.headRow}>
        <View style={{ flex: 1 }}>
          <AppText variant="overline" color={colors.primary}>
            Mahalle deprem senaryosu
          </AppText>
          <AppText variant="h3">{mahalleAdi}</AppText>
        </View>
        {risk.demo && <Badge label="Demo değer" />}
      </View>

      <View style={styles.levelRow}>
        <View style={[styles.dot, { backgroundColor: renk }]} />
        <AppText variant="bodyMedium">
          Göreli risk: {RISK_ETIKET[risk.riskSinifi]} ({risk.riskSinifi}/5)
        </AppText>
      </View>
      <View style={styles.scale}>
        {([1, 2, 3, 4, 5] as RiskSinifi[]).map((s) => (
          <View
            key={s}
            style={[styles.scaleSeg, { backgroundColor: s <= risk.riskSinifi ? colors.risk[s] : '#E6EBE8' }]}
          />
        ))}
      </View>

      <View style={styles.grid}>
        <Stat label="Ağır / çok ağır hasarlı bina" value={sayiYazi(agirToplam)} />
        <Stat label="Geçici barınma ihtiyacı" value={`${sayiYazi(g.geciciBarinma)} kişi`} />
        <Stat label="Hastanede tedavi" value={sayiYazi(g.hastanedeTedavi)} />
        <Stat label="Nüfus" value={risk.nufus ? sayiYazi(risk.nufus) : '—'} />
      </View>

      <AppText variant="caption" color={colors.textMuted} style={{ marginTop: spacing.sm }}>
        Kaynak: {risk.kaynaklar.map((k) => `${k.ad} (${k.yil})`).join(' · ')}
        {risk.demo ? '\nBu sayılar demo içindir; gerçek İBB/TÜİK verisi bağlanınca değişecek.' : ''}
      </AppText>
    </Card>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.stat}>
      <AppText variant="h3">{value}</AppText>
      <AppText variant="caption" color={colors.textMuted}>
        {label}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  center: { alignItems: 'center', justifyContent: 'center', minHeight: 120 },
  headRow: { flexDirection: 'row', alignItems: 'flex-start', gap: spacing.sm },
  levelRow: { flexDirection: 'row', alignItems: 'center', marginTop: spacing.md, gap: spacing.xs },
  dot: { width: 12, height: 12, borderRadius: 6 },
  scale: { flexDirection: 'row', gap: 4, marginTop: spacing.xs },
  scaleSeg: { flex: 1, height: 6, borderRadius: 3 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', marginTop: spacing.md, gap: spacing.sm },
  stat: {
    width: '48%',
    flexGrow: 1,
    backgroundColor: colors.background,
    borderRadius: radius.sm,
    padding: spacing.sm,
  },
});
