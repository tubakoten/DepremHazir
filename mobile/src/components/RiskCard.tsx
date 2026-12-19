import { ActivityIndicator, StyleSheet, View } from 'react-native';
import { Feather } from '@expo/vector-icons';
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

const tr = (s: string) => s.toLocaleLowerCase('tr').replace(/\s+/g, '');

/**
 * Mahalle deprem senaryosu kartı. Veri RiskRepository'den gelir (mock veya İBB/TÜİK API).
 * Risk sınıfı yöntem belgelenene kadar null → kart yalnızca ham İBB göstergelerini gösterir.
 */
export function RiskCard({ mahalleAdi, risk, loading, error }: Props) {
  if (loading || error || !risk) {
    return (
      <Card style={styles.center}>
        {loading ? (
          <ActivityIndicator color={colors.primary} />
        ) : (
          <View style={styles.errRow}>
            <Feather name="info" size={18} color={colors.textMuted} />
            <AppText variant="bodySm" color={colors.textMuted} style={{ flex: 1, marginLeft: 8 }}>
              {error ?? 'Bu mahalle için senaryo verisi bulunamadı.'}
            </AppText>
          </View>
        )}
      </Card>
    );
  }

  const g = risk.gostergeler;
  const agirToplam = g.cokAgirHasarliBina + g.agirHasarliBina;
  const sinif = risk.riskSinifi;
  // İBB 2020 kaydının adı güncel addan farklıysa göster (ör. EYÜP / AKŞEMSETTİN)
  const adFarkli = tr(risk.ibbKaydi.mahalle) !== tr(mahalleAdi);

  return (
    <Card>
      <View style={styles.headRow}>
        <View style={{ flex: 1 }}>
          <AppText variant="overline" color={colors.primary}>
            Mahalle deprem senaryosu
          </AppText>
          <AppText variant="h3">{mahalleAdi}</AppText>
        </View>
        {risk.demo ? <Badge label="Demo değer" /> : <Badge label="İBB 2020" tone="white" />}
      </View>

      {sinif ? (
        <>
          <View style={styles.levelRow}>
            <View style={[styles.dot, { backgroundColor: colors.risk[sinif] }]} />
            <AppText variant="bodyMedium" style={{ flex: 1 }}>
              Göreli risk: {RISK_ETIKET[sinif]} ({sinif}/5)
            </AppText>
            {risk.riskPuani !== null && (
              <AppText variant="caption" color={colors.textMuted}>
                puan {Math.round(risk.riskPuani)}/100
              </AppText>
            )}
          </View>
          <View style={styles.scale}>
            {([1, 2, 3, 4, 5] as RiskSinifi[]).map((s) => (
              <View
                key={s}
                style={[styles.scaleSeg, { backgroundColor: s <= sinif ? colors.risk[s] : '#E6EBE8' }]}
              />
            ))}
          </View>
          <AppText variant="caption" color={colors.textMuted} style={{ marginTop: spacing.xs }}>
            İstanbul'daki mahalleler senaryodaki can güvenliği, barınma ihtiyacı ve ağır bina hasarına göre 5
            eşit gruba ayrıldı; {mahalleAdi} {sinif}. grupta (1 en az, 5 en çok etkilenen).
          </AppText>
        </>
      ) : (
        <AppText variant="bodySm" color={colors.textMuted} style={{ marginTop: spacing.xs }}>
          Göreli risk sınıfı henüz hesaplanmadı; aşağıda senaryonun ham sonuçları var.
        </AppText>
      )}

      {risk.aciklama ? (
          <AppText variant="bodySm" color={colors.textMuted} style={{ marginTop: spacing.sm }}>
            {risk.aciklama}
          </AppText>
        ) : null}

        <View style={styles.grid}>
        <Stat label="Ağır / çok ağır hasarlı bina" value={sayiYazi(agirToplam)} />
        <Stat label="Geçici barınma ihtiyacı" value={`${sayiYazi(g.geciciBarinma)} hane`} />
        <Stat label="Hastanede tedavi" value={sayiYazi(g.hastanedeTedavi)} />
        <Stat label="Nüfus (2025)" value={risk.nufus ? sayiYazi(risk.nufus) : '—'} />
      </View>

      <AppText variant="caption" color={colors.textMuted} style={{ marginTop: spacing.sm }}>
        {risk.uyari}
      </AppText>
      <AppText variant="caption" color={colors.textSubtle} style={{ marginTop: 4 }}>
        Kaynak: {risk.kaynaklar.map((k) => `${k.ad} (${k.yil})`).join(' · ')}
        {adFarkli ? `\nİBB 2020 kaydında: ${risk.ibbKaydi.ilce} / ${risk.ibbKaydi.mahalle}` : ''}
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
  center: { alignItems: 'center', justifyContent: 'center', minHeight: 100 },
  errRow: { flexDirection: 'row', alignItems: 'flex-start' },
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
