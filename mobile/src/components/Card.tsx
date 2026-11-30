import { Pressable, StyleSheet, View, type ViewProps, type ViewStyle } from 'react-native';
import { colors, radius, shadow, spacing } from '@/theme';

type Props = ViewProps & {
  tone?: 'white' | 'mint' | 'navy' | 'info';
  onPress?: () => void;
  padded?: boolean;
  style?: ViewStyle | ViewStyle[];
};

const TONES: Record<NonNullable<Props['tone']>, ViewStyle> = {
  white: { backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border },
  mint: { backgroundColor: colors.surfaceMint, borderWidth: 1, borderColor: '#D6E4DC' },
  navy: { backgroundColor: colors.navy },
  info: { backgroundColor: colors.surfaceInfo },
};

export function Card({ tone = 'white', onPress, padded = true, style, children, ...rest }: Props) {
  const s = [styles.base, TONES[tone], padded && styles.padded, tone === 'white' && shadow.card, style];
  if (onPress) {
    return (
      <Pressable
        onPress={onPress}
        accessibilityRole="button"
        style={({ pressed }) => [...s, pressed && { opacity: 0.9 }]}
        {...rest}
      >
        {children}
      </Pressable>
    );
  }
  return (
    <View style={s} {...rest}>
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  base: { borderRadius: radius.lg, overflow: 'hidden' },
  padded: { padding: spacing.lg },
});
