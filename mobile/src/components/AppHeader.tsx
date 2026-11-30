import type { ReactNode } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { Feather } from '@expo/vector-icons';
import { colors, radius, spacing } from '@/theme';
import { AppText } from './AppText';
import { Logo } from './Logo';

type Props = {
  /** true: sol tarafta geri butonu; false: logo */
  back?: boolean;
  onBack?: () => void;
  subtitle?: string;
  right?: ReactNode;
};

export function Wordmark({ size = 'h3' }: { size?: 'h3' | 'h2' }) {
  return (
    <AppText variant={size} style={{ fontSize: size === 'h3' ? 22 : 26 }}>
      DepremHazır <AppText variant={size} color={colors.primary} style={{ fontSize: size === 'h3' ? 22 : 26 }}>İstanbul</AppText>
    </AppText>
  );
}

export function AppHeader({ back, onBack, subtitle, right }: Props) {
  return (
    <View style={styles.row}>
      {back ? (
        <Pressable
          onPress={onBack ?? (() => (router.canGoBack() ? router.back() : router.replace('/')))}
          style={styles.back}
          accessibilityRole="button"
          accessibilityLabel="Geri"
          hitSlop={8}
        >
          <Feather name="arrow-left" size={24} color={colors.text} />
        </Pressable>
      ) : (
        <Logo size={52} />
      )}
      <View style={{ flex: 1, marginLeft: spacing.sm }}>
        <Wordmark />
        {subtitle && (
          <AppText variant="bodySm" color={colors.textMuted}>
            {subtitle}
          </AppText>
        )}
      </View>
      {right}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', paddingVertical: spacing.sm, marginBottom: spacing.md },
  back: {
    width: 52,
    height: 52,
    borderRadius: radius.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
