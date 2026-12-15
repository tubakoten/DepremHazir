import { Pressable, StyleSheet, View } from 'react-native';
import { router, type Href } from 'expo-router';
import { Feather, Ionicons } from '@expo/vector-icons';
import {
  AppText,
  Badge,
  Button,
  Card,
  HeroIllustration,
  IconBox,
  Logo,
  ProgressRing,
  Screen,
  SegmentBar,
  Wordmark,
} from '@/components';
import { tarihYazi } from '@/lib/cevrimdisi';
import { basHarfler } from '@/lib/utils';
import type { AdimId } from '@/lib/plan';
import { useApp } from '@/state/AppState';
import { colors, radius, spacing } from '@/theme';

/** "Sıradaki küçük adım" kartına basınca nereye gidilir */
const ADIM_HEDEF: Record<AdimId, Href> = {
  hane: { pathname: '/kurulum/hane', params: { donus: '/ana-sayfa' } },
  canta: '/hazirlik',
  bulusma: '/harita',
  iletisim: '/hazirlik',
  sabitleme: '/hazirlik',
  vanalar: '/hazirlik',
  belgeler: '/hazirlik',
  tatbikat: '/hazirlik',
};

/** Figma 7 & 8 — Ana Sayfa */
export default function AnaSayfa() {
  const app = useApp();
  const { plan, canta } = app;
  const ilkAd = app.kullanici?.adSoyad.split(' ')[0] ?? '';

  const halkaMetni =
    plan.yuzde === 0
      ? { b: 'İlk adım için her şey hazır.', a: 'Birlikte başlayalım.' }
      : plan.yuzde === 100
        ? { b: 'Planınızın tamamını bitirdiniz.', a: 'Yılda bir gözden geçirin.' }
        : { b: `${plan.tamamSayisi} / ${plan.adimlar.length} adım tamam.`, a: 'Böyle devam.' };

  return (
    <Screen>
      {/* Üst bar */}
      <View style={styles.topbar}>
        <Logo size={52} />
        <View style={{ flex: 1, marginLeft: spacing.sm }}>
          <Wordmark />
          <AppText variant="bodySm" color={colors.textMuted}>
            Bugünden hazır, birlikte güçlü.
          </AppText>
        </View>
        <Pressable style={styles.bell} accessibilityLabel="Bildirimler" hitSlop={6}>
          <Feather name="bell" size={22} color={colors.text} />
          <View style={styles.bellDot} />
        </Pressable>
      </View>

      {/* Selamlama */}
      <View style={styles.greet}>
        <View style={{ flex: 1 }}>
          <AppText variant="body" color={colors.textMuted}>
            Bugün, güzel bir başlangıç.
          </AppText>
          <AppText variant="h1">
            Merhaba, {ilkAd}
            <AppText variant="h1" color={colors.primary}>
              .
            </AppText>
          </AppText>
        </View>
        <Pressable onPress={() => router.navigate('/profil')} style={styles.avatar}>
          <AppText variant="h3" color={colors.primaryOnSoft}>
            {basHarfler(app.kullanici?.adSoyad ?? '')}
          </AppText>
        </Pressable>
      </View>

      <Pressable style={styles.locRow} onPress={() => router.navigate('/harita')}>
        <Feather name="map-pin" size={18} color={colors.textMuted} />
        <AppText variant="body" color={colors.textMuted} style={{ flex: 1, marginLeft: 8 }} numberOfLines={1}>
          {app.mahalle?.ad} · {app.ilce?.ad} · İstanbul
        </AppText>
        <Badge label="Demo profil" tone="white" style={styles.demoProfil} />
        <Feather name="chevron-right" size={20} color={colors.textMuted} />
      </Pressable>

      {/* Hazırlık yolculuğu kartı */}
      <Card tone="navy" style={styles.journey}>
        <View style={styles.journeyHead}>
          <Feather name="shield" size={18} color={colors.textOnDark} />
          <AppText variant="overline" color={colors.textOnDark} style={{ flex: 1, marginLeft: 8 }}>
            Hazırlık yolculuğunuz
          </AppText>
          <Badge label="Adım adım" tone="navy" />
        </View>
        <View style={styles.journeyBody}>
          <View style={{ flex: 1, paddingRight: spacing.sm }}>
            <AppText variant="h2" color={colors.textOnDark}>
              Her adımınız, içinize su serpsin.
            </AppText>
            <AppText variant="body" color={colors.textOnDarkMuted} style={{ marginTop: spacing.sm }}>
              {halkaMetni.b} {halkaMetni.a}
            </AppText>
          </View>
          <ProgressRing percent={plan.yuzde} />
        </View>
        <SegmentBar done={plan.tamamSayisi} total={plan.adimlar.length} />
        <Button
          title={plan.yuzde === 0 ? 'Planıma başla' : 'Planıma devam et'}
          variant="mint"
          chevron
          style={{ marginTop: spacing.lg }}
          onPress={() => router.navigate('/hazirlik')}
        />
      </Card>

      {/* Sıradaki küçük adım */}
      {plan.siradaki && (
        <>
          <AppText variant="h3" style={styles.section}>
            Sıradaki küçük adım
          </AppText>
          <Card onPress={() => router.push(ADIM_HEDEF[plan.siradaki!.id])} style={styles.nextCard}>
            <IconBox name={plan.siradaki.ikon} tone="blue" />
            <View style={{ flex: 1, marginHorizontal: spacing.md }}>
              <AppText variant="overline" color={colors.primary}>
                {plan.siradaki.ust}
              </AppText>
              <AppText variant="h3" style={{ marginTop: 2 }}>
                {plan.siradaki.baslik}
              </AppText>
              <AppText variant="body" color={colors.textMuted} style={{ marginTop: 4 }}>
                {plan.siradaki.aciklama}
              </AppText>
              <View style={styles.time}>
                <Feather name="clock" size={16} color={colors.textMuted} />
                <AppText variant="bodySm" color={colors.textMuted} style={{ marginLeft: 6 }}>
                  {plan.siradaki.sure}
                </AppText>
              </View>
            </View>
            <Feather name="chevron-right" size={22} color={colors.text} />
          </Card>
        </>
      )}

      {/* Kısayollar */}
      <View style={styles.sectionRow}>
        <AppText variant="h3">Hazırlık kısayolları</AppText>
        <Pressable onPress={() => router.navigate('/hazirlik')} style={styles.seeAll} hitSlop={8}>
          <AppText variant="label" color={colors.primary}>
            Tümünü gör
          </AppText>
          <Feather name="arrow-up-right" size={16} color={colors.primary} />
        </Pressable>
      </View>
      <View style={styles.grid}>
        <Card style={styles.tile} onPress={() => router.navigate('/hazirlik')}>
          <View style={styles.tileTop}>
            <IconBox name="briefcase" tone="mint" />
            <Feather name="chevron-right" size={20} color={colors.textMuted} />
          </View>
          <AppText variant="h3" style={{ marginTop: spacing.md }}>
            Çantam
          </AppText>
          <AppText variant="bodySm" color={colors.textMuted}>
            {canta.hazir}/{canta.kalemler.length} malzeme hazır
          </AppText>
          <View style={styles.miniTrack}>
            <View style={[styles.miniFill, { width: `${(canta.hazir / Math.max(1, canta.kalemler.length)) * 100}%` }]} />
          </View>
        </Card>
        <Card style={styles.tile} onPress={() => router.navigate('/harita')}>
          <View style={styles.tileTop}>
            <IconBox name="map-pin" tone="blue" />
            <Feather name="chevron-right" size={20} color={colors.textMuted} />
          </View>
          <AppText variant="h3" style={{ marginTop: spacing.md }}>
            Buluşma noktam
          </AppText>
          <AppText variant="bodySm" color={colors.textMuted} numberOfLines={2}>
            {app.bulusmaNoktasi ? app.bulusmaNoktasi.ad : 'Temsili alan ve rota'}
          </AppText>
        </Card>
      </View>

      {/* Asistan */}
      <Card tone="mint" onPress={() => router.navigate('/asistan')} style={styles.assist}>
        <View style={styles.assistIcon}>
          <Ionicons name="sparkles-outline" size={24} color={colors.primary} />
        </View>
        <View style={{ flex: 1, marginHorizontal: spacing.md }}>
          <AppText variant="h3">Hazırlıkta yalnız değilsiniz</AppText>
          <AppText variant="bodySm" color={colors.textMuted}>
            Sorularınızı hazırlık asistanına sorun.
          </AppText>
        </View>
        <Feather name="chevron-right" size={22} color={colors.text} />
      </Card>

      {/* Alt banner */}
      <View style={styles.banner}>
        <View style={{ flex: 1, padding: spacing.lg }}>
          <AppText variant="h3" color={colors.primaryOnSoft}>
            Hazırlık evde başlar, birlikte güçlenir.
          </AppText>
          <AppText variant="bodySm" color={colors.textMuted} style={{ marginTop: 4 }}>
            Kendiniz ve sevdikleriniz için.
          </AppText>
        </View>
        <View style={{ alignSelf: 'flex-end' }}>
          <HeroIllustration width={140} height={70} />
        </View>
      </View>

      {/* Çevrimdışı durumu (#26): dokununca Profil'deki "Güncelle" kartına gider */}
      <Pressable style={styles.offline} onPress={() => router.navigate('/profil')} accessibilityRole="button">
        <Feather name="wifi-off" size={18} color={colors.textMuted} />
        <AppText variant="bodySm" color={colors.textMuted} style={{ marginLeft: 8 }}>
          {app.cevrimdisiDurumu.guncelleniyor
            ? 'Çevrimdışı kullanım için kaydediliyor…'
            : app.cevrimdisi?.mahalleId === app.mahalle?.id && app.cevrimdisi
              ? `İnternetsiz de açılır · ${tarihYazi(app.cevrimdisi.tarih)}`
              : 'Çevrimdışı kayıt yok · Profil\'den kaydedin'}
        </AppText>
      </Pressable>
    </Screen>
  );
}

const styles = StyleSheet.create({
  topbar: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: spacing.sm,
    marginHorizontal: -spacing.screen,
    paddingHorizontal: spacing.screen,
    backgroundColor: colors.surface,
    marginBottom: spacing.lg,
  },
  bell: {
    width: 52,
    height: 52,
    borderRadius: 26,
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  bellDot: {
    position: 'absolute',
    top: 12,
    right: 13,
    width: 9,
    height: 9,
    borderRadius: 5,
    backgroundColor: colors.primary,
    borderWidth: 1.5,
    borderColor: colors.surface,
  },
  greet: { flexDirection: 'row', alignItems: 'center' },
  avatar: {
    width: 64,
    height: 64,
    borderRadius: 32,
    backgroundColor: colors.surfaceMint,
    borderWidth: 3,
    borderColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
  },
  locRow: { flexDirection: 'row', alignItems: 'center', marginTop: spacing.lg, marginBottom: spacing.xl },
  demoProfil: { borderWidth: 1, borderColor: colors.border, marginRight: 4 },
  journey: { padding: spacing.xl, borderRadius: radius.xl },
  journeyHead: { flexDirection: 'row', alignItems: 'center' },
  journeyBody: { flexDirection: 'row', alignItems: 'center', marginVertical: spacing.lg },
  section: { marginTop: spacing.xl, marginBottom: spacing.md },
  sectionRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: spacing.xl,
    marginBottom: spacing.md,
  },
  seeAll: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  nextCard: { flexDirection: 'row', alignItems: 'center' },
  time: { flexDirection: 'row', alignItems: 'center', marginTop: spacing.sm },
  grid: { flexDirection: 'row', gap: spacing.sm },
  tile: { flex: 1 },
  tileTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start' },
  miniTrack: { height: 6, borderRadius: 3, backgroundColor: '#E6ECEF', marginTop: spacing.sm, overflow: 'hidden' },
  miniFill: { height: 6, backgroundColor: colors.primary },
  assist: { flexDirection: 'row', alignItems: 'center', marginTop: spacing.lg },
  assistIcon: {
    width: 52,
    height: 52,
    borderRadius: radius.md,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
  },
  banner: {
    flexDirection: 'row',
    backgroundColor: colors.surfaceMint,
    borderRadius: radius.lg,
    marginTop: spacing.lg,
    overflow: 'hidden',
  },
  offline: { flexDirection: 'row', alignItems: 'center', marginTop: spacing.lg },
});
