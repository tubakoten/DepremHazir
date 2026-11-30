import { StyleSheet, View } from 'react-native';
import { colors, spacing } from '@/theme';
import { AppText } from './AppText';

/** "İlk kurulum · 1 / 3 · Konum" + 3 çubuk */
export function StepProgress({ step, total = 3, label }: { step: number; total?: number; label: string }) {
  return (
    <View style={{ marginBottom: spacing.lg }}>
      <View style={styles.bars}>
        {Array.from({ length: total }, (_, i) => (
          <View key={i} style={[styles.bar, i < step && { backgroundColor: colors.primary }]} />
        ))}
      </View>
      <AppText variant="bodySm" color={colors.textMuted} style={{ marginTop: spacing.sm }}>
        İlk kurulum · {step} / {total} · {label}
      </AppText>
    </View>
  );
}

/** Ana sayfadaki koyu karttaki 8 parçalı çubuk */
export function SegmentBar({ done, total }: { done: number; total: number }) {
  return (
    <View style={styles.bars}>
      {Array.from({ length: total }, (_, i) => (
        <View
          key={i}
          style={[styles.seg, { backgroundColor: i < done ? colors.mint : colors.navySoft }]}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  bars: { flexDirection: 'row', gap: 8 },
  bar: { flex: 1, height: 7, borderRadius: 4, backgroundColor: '#E1E7EE' },
  seg: { flex: 1, height: 6, borderRadius: 3 },
});
