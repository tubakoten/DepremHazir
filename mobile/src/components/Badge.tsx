import { StyleSheet, View, type ViewStyle } from 'react-native';
import { colors, radius } from '@/theme';
import { AppText } from './AppText';

type Props = { label: string; tone?: 'mint' | 'white' | 'navy'; style?: ViewStyle };

export function Badge({ label, tone = 'mint', style }: Props) {
  const t = {
    mint: { bg: colors.primarySoft, fg: colors.primaryOnSoft },
    white: { bg: colors.surface, fg: colors.primaryOnSoft },
    navy: { bg: 'rgba(255,255,255,0.12)', fg: colors.textOnDark },
  }[tone];
  return (
    <View style={[styles.badge, { backgroundColor: t.bg }, style]}>
      <AppText variant="overline" color={t.fg} style={tone === 'navy' ? styles.normal : undefined}>
        {label}
      </AppText>
    </View>
  );
}

/** Figma'daki demo rozeti. #26'dan beri veriler oturumla silinmiyor, bu cihazda saklanıyor. */
export function DemoBadge({ style }: { style?: ViewStyle }) {
  return <Badge label="Demo hesap · Veriler bu cihazda" style={style} />;
}

const styles = StyleSheet.create({
  badge: {
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 5,
    borderRadius: radius.sm,
  },
  normal: { textTransform: 'none', letterSpacing: 0 },
});
