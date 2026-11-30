import { useMemo, useState } from 'react';
import { FlatList, Modal, Pressable, StyleSheet, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Feather } from '@expo/vector-icons';
import { colors, fonts, radius, spacing } from '@/theme';
import { AppText } from './AppText';

export type SelectOption = { value: string; label: string; hint?: string };

type Props = {
  label: string;
  placeholder: string;
  options: SelectOption[];
  value: string | null;
  onChange: (value: string) => void;
  disabled?: boolean;
  loading?: boolean;
  searchable?: boolean;
};

export function SelectField({
  label,
  placeholder,
  options,
  value,
  onChange,
  disabled,
  loading,
  searchable = true,
}: Props) {
  const [acik, setAcik] = useState(false);
  const [ara, setAra] = useState('');
  const secili = options.find((o) => o.value === value);

  const filtreli = useMemo(() => {
    const q = ara.trim().toLocaleLowerCase('tr');
    return q ? options.filter((o) => o.label.toLocaleLowerCase('tr').includes(q)) : options;
  }, [ara, options]);

  return (
    <View style={{ marginBottom: spacing.lg }}>
      <AppText variant="h3" style={{ marginBottom: spacing.sm }}>
        {label}
      </AppText>
      <Pressable
        disabled={disabled || loading}
        onPress={() => setAcik(true)}
        accessibilityRole="button"
        accessibilityLabel={`${label}: ${secili?.label ?? placeholder}`}
        style={[styles.field, (disabled || loading) && styles.fieldPasif]}
      >
        <AppText variant="body" color={secili ? colors.text : colors.textMuted} style={{ fontSize: 17 }}>
          {loading ? 'Yükleniyor…' : (secili?.label ?? placeholder)}
        </AppText>
        <Feather name="chevron-down" size={18} color={colors.primary} />
      </Pressable>

      <Modal visible={acik} animationType="slide" presentationStyle="pageSheet" onRequestClose={() => setAcik(false)}>
        <SafeAreaView style={styles.modal} edges={['top', 'bottom']}>
          <View style={styles.modalHeader}>
            <AppText variant="h2">{label}</AppText>
            <Pressable onPress={() => setAcik(false)} hitSlop={12} accessibilityLabel="Kapat">
              <Feather name="x" size={26} color={colors.text} />
            </Pressable>
          </View>
          {searchable && (
            <TextInput
              value={ara}
              onChangeText={setAra}
              placeholder="Ara…"
              placeholderTextColor={colors.textSubtle}
              style={styles.search}
              autoCorrect={false}
            />
          )}
          <FlatList
            data={filtreli}
            keyExtractor={(o) => o.value}
            keyboardShouldPersistTaps="handled"
            contentContainerStyle={{ paddingBottom: spacing.xxl }}
            renderItem={({ item }) => (
              <Pressable
                onPress={() => {
                  onChange(item.value);
                  setAra('');
                  setAcik(false);
                }}
                style={({ pressed }) => [styles.row, pressed && { backgroundColor: colors.surfaceMint }]}
              >
                <View style={{ flex: 1 }}>
                  <AppText variant="bodyMedium">{item.label}</AppText>
                  {item.hint && (
                    <AppText variant="caption" color={colors.primary}>
                      {item.hint}
                    </AppText>
                  )}
                </View>
                {item.value === value && <Feather name="check" size={20} color={colors.primary} />}
              </Pressable>
            )}
            ListEmptyComponent={
              <AppText variant="body" color={colors.textMuted} style={{ padding: spacing.screen }}>
                Sonuç bulunamadı.
              </AppText>
            }
          />
        </SafeAreaView>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  field: {
    minHeight: 58,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.borderStrong,
    backgroundColor: colors.surface,
    paddingHorizontal: spacing.lg,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  fieldPasif: { backgroundColor: colors.surfaceDisabled },
  modal: { flex: 1, backgroundColor: colors.background },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: spacing.screen,
  },
  search: {
    marginHorizontal: spacing.screen,
    marginBottom: spacing.sm,
    height: 48,
    borderRadius: radius.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    paddingHorizontal: spacing.md,
    fontFamily: fonts.regular,
    fontSize: 16,
    color: colors.text,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: spacing.screen,
    paddingVertical: 14,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
});
