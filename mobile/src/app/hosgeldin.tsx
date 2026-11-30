import { StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import {
  AppHeader,
  AppText,
  Button,
  DemoBadge,
  HeroIllustration,
  Screen,
} from '@/components';
import { colors, radius, spacing } from '@/theme';

/** Figma 1 — Karşılama */
export default function Hosgeldin() {
  return (
    <Screen>
      <AppHeader />
      <DemoBadge style={{ marginBottom: spacing.lg }} />

      <View style={styles.hero}>
        <View style={styles.heroText}>
          <View style={styles.kicker}>
            <View style={styles.dot} />
            <AppText variant="overline" color={colors.primaryOnSoft}>
              İstanbul için, birlikte.
            </AppText>
          </View>
          <AppText variant="display">Hazırlık bugün.</AppText>
          <AppText variant="display" color={colors.primary}>
            İçiniz yarın rahat.
          </AppText>
          <AppText variant="body" color={colors.textMuted} style={{ marginTop: spacing.sm, fontSize: 17 }}>
            Evinizden mahallenize, küçük adımlarla daha hazırlıklı bir yaşam.
          </AppText>
        </View>
        <View style={{ alignItems: 'center' }}>
          <HeroIllustration width={340} height={170} />
        </View>
        <View style={styles.heroBand}>
          <AppText variant="bodyMedium" color={colors.textOnDark}>
            ✓ Size özel plan
          </AppText>
          <AppText variant="bodyMedium" color={colors.textOnDark}>
            ✓ Adım adım rehber
          </AppText>
        </View>
      </View>

      <AppText variant="body" color={colors.textMuted} style={{ marginVertical: spacing.lg }}>
        Gerçek hesap oluşturmayan demo prototip. Sunucuya veri gönderilmez. Yalnızca kurgu ad, e-posta
        ve şifre kullanın.
      </AppText>

      <Button
        title="Demo kayıt oluştur"
        arrow
        onPress={() => router.push({ pathname: '/giris', params: { mod: 'kayit' } })}
      />
      <Button
        title="Demo giriş yap"
        variant="secondary"
        style={{ marginTop: spacing.md }}
        onPress={() => router.push({ pathname: '/giris', params: { mod: 'giris' } })}
      />
      <AppText variant="body" color={colors.textMuted} align="center" style={{ marginTop: spacing.lg }}>
        İstanbul için birlikte hazırlanalım.
      </AppText>
    </Screen>
  );
}

const styles = StyleSheet.create({
  hero: {
    backgroundColor: colors.surfaceMint,
    borderRadius: radius.xl,
    borderWidth: 1,
    borderColor: '#D6E4DC',
    overflow: 'hidden',
  },
  heroText: { padding: spacing.xl, paddingBottom: spacing.sm },
  kicker: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: spacing.md },
  dot: { width: 10, height: 10, borderRadius: 5, backgroundColor: colors.primary },
  heroBand: {
    backgroundColor: colors.navy,
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingHorizontal: spacing.xl,
    paddingVertical: spacing.md,
  },
});
