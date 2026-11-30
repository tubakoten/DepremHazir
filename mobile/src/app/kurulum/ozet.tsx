import { StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import {
  AppHeader,
  AppText,
  Button,
  Card,
  DemoBadge,
  IconBox,
  Screen,
  StepProgress,
} from '@/components';
import { haneOzetMetni } from '@/lib/hane';
import { useApp } from '@/state/AppState';
import { colors, spacing } from '@/theme';

/** İlk kurulum 3/3 · Özet (Figma'da yok — kurulumu kapatan onay ekranı). */
export default function Ozet() {
  const app = useApp();

  const bitir = () => {
    app.kurulumuBitir();
    router.replace('/ana-sayfa');
  };

  return (
    <Screen footer={<Button title="Planımı oluştur" arrow onPress={bitir} />}>
      <AppHeader back />
      <DemoBadge style={{ marginBottom: spacing.lg }} />
      <StepProgress step={3} label="Özet" />

      <AppText variant="h1">Her şey hazır.</AppText>
      <AppText variant="body" color={colors.textMuted} style={{ marginTop: spacing.sm, marginBottom: spacing.xl, fontSize: 17 }}>
        Planınızı bu bilgilere göre oluşturacağız. İstediğiniz zaman Profil sekmesinden
        değiştirebilirsiniz.
      </AppText>

      <Card style={styles.row}>
        <IconBox name="map-pin" tone="blue" />
        <View style={styles.text}>
          <AppText variant="caption" color={colors.textMuted}>
            Konum
          </AppText>
          <AppText variant="h3">
            {app.mahalle?.ad ?? '—'} · {app.ilce?.ad ?? '—'}
          </AppText>
        </View>
        <Button
          title="Değiştir"
          variant="link"
          onPress={() => router.push('/kurulum/konum')}
          style={{ minHeight: 40, paddingHorizontal: 0 }}
        />
      </Card>

      <Card style={styles.row}>
        <IconBox name="users" tone="mint" />
        <View style={styles.text}>
          <AppText variant="caption" color={colors.textMuted}>
            Hane
          </AppText>
          <AppText variant="h3">
            {app.household ? haneOzetMetni(app.household) : 'Daha sonra tamamlanacak'}
          </AppText>
        </View>
        <Button
          title={app.household ? 'Değiştir' : 'Ekle'}
          variant="link"
          onPress={() => router.push('/kurulum/hane')}
          style={{ minHeight: 40, paddingHorizontal: 0 }}
        />
      </Card>

      {!app.household && (
        <Card tone="info">
          <AppText variant="body">
            Hane bilgisi olmadan genel bir plan oluşturulur. Bebek, yaşlı, ilaç veya evcil hayvan gibi
            ihtiyaçlar ancak hanenizi tanıttığınızda plana eklenir.
          </AppText>
        </Card>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.md, marginBottom: spacing.sm },
  text: { flex: 1 },
});
