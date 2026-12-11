import { useEffect, useRef } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import MapView, { Marker } from 'react-native-maps';
import { router } from 'expo-router';
import { Feather } from '@expo/vector-icons';
import { AppText, Badge, Button, Card, RiskCard } from '@/components';
import { riskRepo, toplanmaRepo } from '@/data/repositories';
import type { Coordinate, ToplanmaAlani } from '@/data/types';
import { mesafeMetre, mesafeYazi, sayiYazi, useAsync } from '@/lib/utils';
import { useApp } from '@/state/AppState';
import { colors, radius, spacing } from '@/theme';

/**
 * Harita sekmesi: seçili mahalle + risk kartı + toplanma alanları.
 * Veri: riskRepo / toplanmaRepo (şimdi mock, sonra İBB/TÜİK + toplanma_alanlari.xlsx).
 * Sonraki adımlar: mahalle sınırı poligonu (OSM admin_level=8), OSMnx yürüme rotası.
 */
export default function Harita() {
  const app = useApp();
  const mahalle = app.mahalle!;
  const mapRef = useRef<MapView>(null);
  // Mahalle merkezi yalnızca pilot ilçelerde var; yoksa ilçe merkezine odaklan
  const odak: Coordinate = mahalle.merkez ?? app.ilce!.merkez;
  const zoom = mahalle.merkez ? 0.018 : 0.06;

  const risk = useAsync(() => riskRepo.mahalleRiski(mahalle), [mahalle.id]);
  const alanlar = useAsync(() => toplanmaRepo.mahalledekiler(mahalle), [mahalle.id]);

  // Mahalle değişince haritayı ortala
  useEffect(() => {
    mapRef.current?.animateToRegion({ ...odak, latitudeDelta: zoom, longitudeDelta: zoom }, 400);
  }, [odak, zoom]);

  const odakla = (c: Coordinate) =>
    mapRef.current?.animateToRegion({ ...c, latitudeDelta: 0.008, longitudeDelta: 0.008 }, 400);

  const secili = app.bulusmaNoktasi;

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <View style={styles.header}>
        <View style={{ flex: 1 }}>
          <AppText variant="overline" color={colors.primary}>
            {app.ilce?.ad} · İstanbul
          </AppText>
          <AppText variant="h2">{mahalle.ad}</AppText>
        </View>
        <Button
          title="Değiştir"
          variant="link"
          onPress={() => router.push({ pathname: '/kurulum/konum', params: { donus: '/harita' } })}
          style={{ minHeight: 40, paddingHorizontal: 0 }}
        />
      </View>

      <View style={styles.mapWrap}>
        <MapView
          ref={mapRef}
          style={StyleSheet.absoluteFill}
          initialRegion={{ ...odak, latitudeDelta: zoom, longitudeDelta: zoom }}
          showsPointsOfInterests={false}
          toolbarEnabled={false}
        >
          {mahalle.merkez && (
            <Marker coordinate={mahalle.merkez} title={mahalle.ad} description="Mahalle merkezi (yaklaşık)">
              <View style={styles.homePin}>
                <Feather name="home" size={16} color={colors.textOnDark} />
              </View>
            </Marker>
          )}
          {(alanlar.data ?? [])
            .filter((a): a is ToplanmaAlani & { konum: Coordinate } => a.konum !== null)
            .map((a) => (
              <Marker
                key={a.id}
                coordinate={a.konum}
                title={a.ad}
                description={a.demo ? 'Temsili konum (demo)' : undefined}
                pinColor={secili?.id === a.id ? colors.primary : colors.navy}
              />
            ))}
        </MapView>
        {!mahalle.merkez && (
          <View style={styles.mapNote}>
            <AppText variant="caption">Mahalle konumu henüz yok; ilçe gösteriliyor.</AppText>
          </View>
        )}
      </View>

      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <RiskCard mahalleAdi={mahalle.ad} risk={risk.data} loading={risk.loading} error={risk.error} />

        <View style={styles.sectionRow}>
          <AppText variant="h3">Toplanma alanları</AppText>
          {alanlar.data?.some((a) => a.demo) && <Badge label="Temsili" />}
        </View>
        <AppText variant="bodySm" color={colors.textMuted} style={{ marginBottom: spacing.sm }}>
          Birini hanenizin buluşma noktası olarak seçin. Mesafeler mahalle merkezinden kuş uçuşudur;
          yürüme rotası sonraki sürümde.
        </AppText>

        {alanlar.loading && <Card><AppText variant="body">Yükleniyor…</AppText></Card>}
        {alanlar.error && (
          <Card tone="info">
            <AppText variant="body">{alanlar.error}</AppText>
            <Button title="Tekrar dene" variant="link" onPress={alanlar.reload} />
          </Card>
        )}

        {alanlar.data?.length === 0 && (
          <Card tone="info">
            <AppText variant="body">
              {app.ilce?.pilot
                ? 'Bu mahalle için toplanma alanı verisi henüz yok.'
                : 'Toplanma alanı verisi şimdilik yalnızca pilot ilçelerde (Kadıköy, Maltepe) var.'}
            </AppText>
          </Card>
        )}

        {alanlar.data?.map((a) => {
          const seciliMi = secili?.id === a.id;
          const mesafe =
            a.konum && mahalle.merkez ? mesafeYazi(mesafeMetre(mahalle.merkez, a.konum)) : null;
          return (
            <Card key={a.id} style={[styles.area, seciliMi ? styles.areaSecili : {}]}>
              <Pressable style={{ flex: 1 }} onPress={() => a.konum && odakla(a.konum)}>
                <AppText variant="h3">{a.ad}</AppText>
                <AppText variant="bodySm" color={colors.textMuted}>
                  {[mesafe, a.alanM2 ? `${sayiYazi(a.alanM2)} m²` : 'Alan bilgisi yok'].filter(Boolean).join(' · ')}
                </AppText>
              </Pressable>
              <Pressable
                onPress={() => app.bulusmaSec(seciliMi ? null : a)}
                style={[styles.pick, seciliMi && styles.pickOn]}
                accessibilityRole="button"
                accessibilityLabel={seciliMi ? 'Buluşma noktası seçimini kaldır' : 'Buluşma noktası yap'}
              >
                <Feather name={seciliMi ? 'check' : 'flag'} size={16} color={seciliMi ? colors.textOnDark : colors.primary} />
                <AppText variant="label" color={seciliMi ? colors.textOnDark : colors.primary} style={{ marginLeft: 6 }}>
                  {seciliMi ? 'Buluşma noktam' : 'Seç'}
                </AppText>
              </Pressable>
            </Card>
          );
        })}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: spacing.screen,
    paddingVertical: spacing.sm,
  },
  mapWrap: {
    height: 260,
    marginHorizontal: spacing.screen,
    borderRadius: radius.lg,
    overflow: 'hidden',
    backgroundColor: colors.surfaceMint,
  },
  mapNote: {
    position: 'absolute',
    left: 10,
    bottom: 10,
    backgroundColor: colors.surface,
    borderRadius: radius.sm,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  homePin: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: colors.navy,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 2,
    borderColor: colors.surface,
  },
  content: { padding: spacing.screen, paddingBottom: spacing.xxl },
  sectionRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: spacing.xl,
    marginBottom: 4,
  },
  area: { flexDirection: 'row', alignItems: 'center', marginBottom: spacing.sm, padding: spacing.md },
  areaSecili: { borderColor: colors.primary, borderWidth: 2 },
  pick: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 14,
    height: 40,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.primary,
    marginLeft: spacing.sm,
  },
  pickOn: { backgroundColor: colors.primary },
});
