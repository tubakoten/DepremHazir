import { useState } from 'react';
import { Pressable, StyleSheet, TextInput, View, type TextInputProps } from 'react-native';
import { colors, fonts, radius, spacing } from '@/theme';
import { AppText } from './AppText';

type Props = TextInputProps & {
  label: string;
  error?: string | null;
  password?: boolean;
};

export function TextField({ label, error, password, style, ...rest }: Props) {
  const [goster, setGoster] = useState(false);
  const [odak, setOdak] = useState(false);
  return (
    <View style={styles.wrap}>
      <AppText variant="label" style={styles.label}>
        {label}
      </AppText>
      <View
        style={[
          styles.field,
          odak && { borderColor: colors.primary },
          !!error && { borderColor: colors.danger },
          rest.multiline && styles.multi,
        ]}
      >
        <TextInput
          placeholderTextColor={colors.textSubtle}
          secureTextEntry={password && !goster}
          autoCapitalize={password ? 'none' : rest.autoCapitalize}
          autoCorrect={password ? false : rest.autoCorrect}
          onFocus={(e) => {
            setOdak(true);
            rest.onFocus?.(e);
          }}
          onBlur={(e) => {
            setOdak(false);
            rest.onBlur?.(e);
          }}
          style={[styles.input, rest.multiline && styles.inputMulti, style]}
          {...rest}
        />
        {password && (
          <Pressable onPress={() => setGoster((g) => !g)} hitSlop={10} accessibilityRole="button">
            <AppText variant="label" color={colors.primary}>
              {goster ? 'Gizle' : 'Göster'}
            </AppText>
          </Pressable>
        )}
      </View>
      {!!error && (
        <AppText variant="caption" color={colors.danger} style={{ marginTop: 6 }}>
          {error}
        </AppText>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { marginBottom: spacing.lg },
  label: { marginBottom: spacing.xs },
  field: {
    minHeight: 58,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.borderStrong,
    backgroundColor: colors.surface,
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: spacing.lg,
  },
  multi: { alignItems: 'flex-start', paddingVertical: spacing.sm },
  input: { flex: 1, fontFamily: fonts.medium, fontSize: 17, color: colors.text, paddingVertical: 12 },
  inputMulti: { minHeight: 140, textAlignVertical: 'top', fontFamily: fonts.regular, lineHeight: 26 },
});
