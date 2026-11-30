import { Linking, StyleSheet, View } from 'react-native';
import { Feather } from '@expo/vector-icons';
import type { VeriKaynagiBilgisi } from '@/data/types';
import { colors, spacing } from '@/theme';
import { AppText } from './AppText';
import { Badge } from './Badge';
import { Card } from './Card';

/** "VERİ KAYNAĞI" kutusu — her veri ekranında kaynağı açıkça gösteriyoruz. */
export function SourceBox({ kaynak, ek }: { kaynak: VeriKaynagiBilgisi; ek?: string }) {
  return (
    <Card style={{ marginBottom: spacing.lg }}>
      <Badge label="Veri kaynağı" style={{ marginBottom: spacing.sm }} />
      <AppText variant="body" color={colors.textMuted}>
        {kaynak.url ? (
          <AppText
            variant="bodyMedium"
            color={colors.primary}
            style={styles.link}
            onPress={() => kaynak.url && Linking.openURL(kaynak.url)}
          >
            {kaynak.ad} <Feather name="arrow-up-right" size={15} color={colors.primary} />
          </AppText>
        ) : (
          <AppText variant="bodyMedium">{kaynak.ad}</AppText>
        )}{' '}
        {kaynak.aciklama}
      </AppText>
      <View style={{ height: spacing.sm }} />
      <AppText variant="body" color={colors.textMuted}>
        Veri seti sürümü: {kaynak.surum} · Güncelleme: {kaynak.guncelleme}
      </AppText>
      {ek && (
        <AppText variant="body" color={colors.textMuted} style={{ marginTop: spacing.sm }}>
          {ek}
        </AppText>
      )}
    </Card>
  );
}

const styles = StyleSheet.create({ link: { textDecorationLine: 'underline' } });
