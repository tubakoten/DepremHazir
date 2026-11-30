import { StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { AppText, Badge, Button, Card, DemoBadge, IconBox, Screen } from '@/components';
import { DATA_SOURCE } from '@/data/config';
import { haneOzetMetni } from '@/lib/hane';
import { basHarfler } from '@/lib/utils';
import { useApp } from '@/state/AppState';
import { colors, spacing } from '@/theme';

/** Profil sekmesi — demo hesap, konum ve hane bilgisi, oturumu kapatma. */
export default function Profil() {
  const app = useApp();
  const k = app.kullanici!;

  // Oturum kapanınca (tabs)/_layout.tsx kendiliğinden /hosgeldin'e yönlendirir.
  const cikis = () => app.cikisYap();

  return (
    <Screen>
      <View style={styles.head}>
        <View style={styles.avatar}>
          <AppText variant="h2" color={colors.primaryOnSoft}>
            {basHarfler(k.adSoyad)}
          </AppText>
        </View>
        <AppText variant="h2" style={{ marginTop: spacing.sm }}>
          {k.adSoyad}
        </AppText>
        <AppText variant="body" color={colors.textMuted}>
          {k.eposta}
        </AppText>
        <DemoBadge style={{ alignSelf: 'center', marginTop: spacing.sm }} />
      </View>

      <Card style={styles.row}>
        <IconBox name="map-pin" tone="blue" size={48} />
        <View style={styles.text}>
          <AppText variant="caption" color={colors.textMuted}>
            Mahalle
          </AppText>
          <AppText variant="h3">
            {app.mahalle?.ad} · {app.ilce?.ad}
          </AppText>
        </View>
        <Button
          title="Değiştir"
          variant="link"
          style={styles.link}
          onPress={() => router.push({ pathname: '/kurulum/konum', params: { donus: '/profil' } })}
        />
      </Card>

      <Card style={styles.row}>
        <IconBox name="users" tone="mint" size={48} />
        <View style={styles.text}>
          <AppText variant="caption" color={colors.textMuted}>
            Hane
          </AppText>
          <AppText variant="h3">{app.household ? haneOzetMetni(app.household) : 'Henüz eklenmedi'}</AppText>
        </View>
        <Button
          title={app.household ? 'Düzenle' : 'Ekle'}
          variant="link"
          style={styles.link}
          onPress={() => router.push({ pathname: '/kurulum/hane', params: { donus: '/profil' } })}
        />
      </Card>

      <Card style={styles.row}>
        <IconBox name="flag" tone="blue" size={48} />
        <View style={styles.text}>
          <AppText variant="caption" color={colors.textMuted}>
            Buluşma noktası
          </AppText>
          <AppText variant="h3">{app.bulusmaNoktasi?.ad ?? 'Seçilmedi'}</AppText>
        </View>
        <Button title="Harita" variant="link" style={styles.link} onPress={() => router.navigate('/harita')} />
      </Card>

      <Card tone="info" style={{ marginTop: spacing.md }}>
        <View style={styles.infoHead}>
          <AppText variant="label">Bu prototip hakkında</AppText>
          <Badge label={DATA_SOURCE === 'mock' ? 'Sahte veri' : 'API'} tone="white" />
        </View>
        <AppText variant="bodySm" color={colors.textMuted}>
          Bilgileriniz yalnızca bu oturumda, cihazın belleğinde tutulur ve uygulama kapanınca silinir.
          Risk ve toplanma alanı bilgileri {DATA_SOURCE === 'mock' ? 'demo amaçlıdır' : 'sunucudan gelir'}.
          DepremHazır İstanbul, Doğuş Üniversitesi COME 491 bitirme projesidir.
        </AppText>
      </Card>

      <Button title="Demo oturumu kapat" variant="secondary" onPress={cikis} style={{ marginTop: spacing.xl }} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  head: { alignItems: 'center', paddingVertical: spacing.xl },
  avatar: {
    width: 88,
    height: 88,
    borderRadius: 44,
    backgroundColor: colors.surfaceMint,
    borderWidth: 3,
    borderColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
  },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.md, marginBottom: spacing.sm, padding: spacing.md },
  text: { flex: 1 },
  link: { minHeight: 40, paddingHorizontal: 0 },
  infoHead: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 },
});
