import type { ComponentProps } from 'react';
import { StyleSheet, View } from 'react-native';
import { Feather } from '@expo/vector-icons';
import { colors, radius } from '@/theme';

type Props = {
  name: ComponentProps<typeof Feather>['name'];
  tone?: 'mint' | 'blue' | 'white';
  size?: number;
};

export function IconBox({ name, tone = 'mint', size = 56 }: Props) {
  const t = {
    mint: { bg: colors.iconMintBg, fg: colors.primary },
    blue: { bg: colors.iconBlueBg, fg: colors.iconBlue },
    white: { bg: colors.surface, fg: colors.primary },
  }[tone];
  return (
    <View style={[styles.box, { width: size, height: size, backgroundColor: t.bg }]}>
      <Feather name={name} size={size * 0.45} color={t.fg} />
    </View>
  );
}

const styles = StyleSheet.create({
  box: { borderRadius: radius.md, alignItems: 'center', justifyContent: 'center' },
});
