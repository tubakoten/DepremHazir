import { Pressable, StyleSheet, View } from 'react-native';
import { colors, radius, shadow } from '@/theme';
import { AppText } from './AppText';

type Props<T extends string> = {
  options: { value: T; label: string }[];
  value: T;
  onChange: (v: T) => void;
};

export function SegmentedControl<T extends string>({ options, value, onChange }: Props<T>) {
  return (
    <View style={styles.wrap} accessibilityRole="tablist">
      {options.map((o) => {
        const secili = o.value === value;
        return (
          <Pressable
            key={o.value}
            onPress={() => onChange(o.value)}
            accessibilityRole="tab"
            accessibilityState={{ selected: secili }}
            style={[styles.item, secili && styles.itemSecili]}
          >
            <AppText variant="h3" color={secili ? colors.primaryOnSoft : colors.textMuted}>
              {o.label}
            </AppText>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    flexDirection: 'row',
    backgroundColor: '#E9EEEA',
    borderRadius: radius.md,
    padding: 6,
    borderWidth: 1,
    borderColor: colors.border,
  },
  item: { flex: 1, height: 50, alignItems: 'center', justifyContent: 'center', borderRadius: 12 },
  itemSecili: { backgroundColor: colors.surface, ...shadow.card },
});
