import { ActivityIndicator, Pressable, StyleSheet, View, type ViewStyle } from 'react-native';
import { Feather } from '@expo/vector-icons';
import { colors, radius, shadow } from '@/theme';
import { AppText } from './AppText';

type Variant = 'primary' | 'secondary' | 'mint' | 'link';

type Props = {
  title: string;
  onPress?: () => void;
  variant?: Variant;
  disabled?: boolean;
  loading?: boolean;
  arrow?: boolean; // başlıktan sonra →
  chevron?: boolean; // sağa yaslı ›
  style?: ViewStyle;
};

export function Button({
  title,
  onPress,
  variant = 'primary',
  disabled,
  loading,
  arrow,
  chevron,
  style,
}: Props) {
  const v = VARIANTS[variant];
  const pasif = disabled || loading;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ disabled: !!pasif }}
      onPress={onPress}
      disabled={pasif}
      style={({ pressed }) => [
        styles.base,
        v.container,
        variant === 'primary' && !pasif && shadow.button,
        disabled && variant === 'primary' && { backgroundColor: colors.disabled },
        pressed && !pasif && { opacity: 0.85, transform: [{ scale: 0.99 }] },
        chevron && { justifyContent: 'space-between', paddingHorizontal: 24 },
        style,
      ]}
    >
      {loading ? (
        <ActivityIndicator color={v.text} />
      ) : (
        <>
          <View style={styles.row}>
            <AppText variant="button" color={v.text}>
              {title}
            </AppText>
            {arrow && <Feather name="arrow-right" size={20} color={v.text} style={{ marginLeft: 8 }} />}
          </View>
          {chevron && <Feather name="chevron-right" size={22} color={v.text} />}
        </>
      )}
    </Pressable>
  );
}

const VARIANTS: Record<Variant, { container: ViewStyle; text: string }> = {
  primary: { container: { backgroundColor: colors.primary }, text: colors.textOnDark },
  secondary: {
    container: { backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.borderStrong },
    text: colors.text,
  },
  mint: { container: { backgroundColor: colors.mint }, text: colors.navy },
  link: { container: { backgroundColor: 'transparent', minHeight: 44 }, text: colors.primary },
};

const styles = StyleSheet.create({
  base: {
    minHeight: 58,
    borderRadius: radius.md,
    alignItems: 'center',
    justifyContent: 'center',
    flexDirection: 'row',
    paddingHorizontal: 20,
  },
  row: { flexDirection: 'row', alignItems: 'center' },
});
