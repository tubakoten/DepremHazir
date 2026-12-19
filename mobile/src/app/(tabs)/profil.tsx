import { StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { AppText, Badge, Button, Card, DemoBadge, IconBox, Screen } from '@/components';
import { DATA_SOURCE } from '@/data/config';
import { tarihYazi } from '@/lib/cevrimdisi';
import { haneOzetMetni } from '@/lib/hane';
import { basHarfler } from '@/lib/utils';
import { useApp } from '@/state/AppState';
import { colors, spacing } from '@/theme';

/** Profil sekmesi — demo hesap, konum ve hane bilgisi, çevrimdışı kullanım, oturumu kapatma. */
export default function Profil() {
  const app = useApp();
  const k = app.kullanici!;

  // Çevrimdışı kullanım (#26): seçili mahallenin sunucu verisi cihazda mı, ne zaman indirildi
  const { guncelleniyor, hata } = app.cevrimdisiDurumu;
  const kayitli = app.cevrimdisi?.mahalleId === app.mahalle?.id ? app.cevrimdisi : null;
  const cevrimdisiMetni = guncelleniyor
    ? 'Güncelleniyor…'
    : kayitli
      ? `Hazır · ${tarihYazi(kayitli.tarih)}`
      : 'Henüz kaydedilmedi';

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
          {app.bulusmaNoktasi?.adres && (
            <AppText variant="caption" color={colors.textMuted}>
              {app.bulusmaNoktasi.adres}
            </AppText>
          )}
        </View>
        <Button title="Harita" variant="link" style={styles.link} onPress={() => router.navigate('/harita')} />
      </Card>

      <Card style={styles.row}>
        <IconBox name="download-cloud" tone="mint" size={48} />
        <View style={styles.text}>
          <AppText variant="caption" color={colors.textMuted}>
            Çevrimdışı kullanım
          </AppText>
          <AppText variant="h3">{cevrimdisiMetni}</AppText>
          <AppText variant="caption" color={hata && !guncelleniyor ? colors.text : colors.textMuted}>
            {hata && !guncelleniyor
              ? `${hata}${kayitli ? ' Önceki kayıt kullanılmaya devam ediyor.' : ''}`
              : 'Risk kartı, toplanma alanları ve buluşma noktanız internet yokken de açılır.'}
          </AppText>
        </View>
        <Button
          title="Güncelle"
          variant="link"
          style={styles.link}
          loading={guncelleniyor}
          onPress={app.cevrimdisiGuncelle}
        />
      </Card>

      <Card tone="info" style={{ marginTop: spacing.md }}>
        <View style={styles.infoHead}>
          <AppText variant="label">Bu prototip hakkında</AppText>
          <Badge label={DATA_SOURCE === 'mock' ? 'Sahte veri' : 'API'} tone="white" />
        </View>
        <AppText variant="bodySm" color={colors.textMuted}>
          Hane profiliniz, mahalleniz ve seçimleriniz bu cihazda saklanır.
          {DATA_SOURCE === 'api' && ' Kişisel plan istediğinizde onaylı profil ve mahalle kodu uygulama sunucusunda işlenir. Bu bilgiler Gemini’ye gönderilmez.'}
          Oturumu kapatınca bu cihazdan da silinir.
          Risk ve toplanma alanı bilgileri {DATA_SOURCE === 'mock' ? 'demo amaçlıdır' : 'sunucudan gelir'}.
          DepremHazır İstanbul, Doğuş Üniversitesi COME 491 bitirme projesidir.
        </AppText>
      </Card>

      <Button
        title="Oturumu kapat ve verileri sil"
        variant="secondary"
        onPress={cikis}
        style={{ marginTop: spacing.xl }}
      />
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
