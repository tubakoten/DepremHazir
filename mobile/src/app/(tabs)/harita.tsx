import { useEffect, useMemo, useRef, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import MapView, { Marker, Polygon } from 'react-native-maps';
import { router } from 'expo-router';
import { Feather } from '@expo/vector-icons';
import { AppText, Badge, Button, Card, RISK_ETIKET, RiskCard } from '@/components';
import { konumRepo, riskRepo, toplanmaRepo } from '@/data/repositories';
import type { Coordinate, MahalleSiniri, RiskSinifi, ToplanmaAlani } from '@/data/types';
import { mesafeYazi, sayiYazi, useAsync } from '@/lib/utils';
import { useApp } from '@/state/AppState';
import { colors, radius, spacing } from '@/theme';

/** Hex renge saydamlık ekler: #RRGGBB → #RRGGBBAA */
const saydam = (hex: string, alfa: number) =>
  hex + Math.round(alfa * 255).toString(16).padStart(2, '0');

const SINIFSIZ_RENK = '#9AA5B1';

/**
 * Harita sekmesi: ilçedeki mahalleler göreli risk rengine boyanır, seçili mahalle vurgulanır,
 * altında risk kartı ve toplanma alanları.
 * Veri: konumRepo.sinirlar (OSM poligonları, yalnızca pilot ilçeler), riskRepo, toplanmaRepo.
 * Toplanma alanları: API modunda belediye listesi + OSM (#5, #8), mahalle merkezine en yakın 3 alan.
 * Sonraki adım: OSMnx yürüme rotası.
 */
export default function Harita() {
  const app = useApp();
  const mahalle = app.mahalle!;
  const ilce = app.ilce!;
  const mapRef = useRef<MapView>(null);
  const [dokunulan, setDokunulan] = useState<MahalleSiniri | null>(null);

  // Mahalle merkezi yalnızca pilot ilçelerde var; yoksa ilçe merkezine odaklan
  const odak: Coordinate = mahalle.merkez ?? ilce.merkez;
  const zoom = mahalle.merkez ? 0.018 : 0.06;

  const risk = useAsync(() => riskRepo.mahalleRiski(mahalle), [mahalle.id]);
  const alanlar = useAsync(() => toplanmaRepo.mahalledekiler(mahalle), [mahalle.id]);
  const sinirlar = useAsync(() => konumRepo.sinirlar(ilce.id), [ilce.id]);

  const seciliSinir = useMemo(
    () => sinirlar.data?.find((s) => s.mahalleId === mahalle.id) ?? null,
    [sinirlar.data, mahalle.id],
  );

  // Mahalle değişince: sınırı varsa sınırına sığdır, yoksa merkeze odaklan
  useEffect(() => {
    setDokunulan(null);
    if (seciliSinir) {
      mapRef.current?.fitToCoordinates(seciliSinir.halkalar[0], {
        edgePadding: { top: 40, right: 40, bottom: 40, left: 40 },
        animated: true,
      });
    } else {
      mapRef.current?.animateToRegion({ ...odak, latitudeDelta: zoom, longitudeDelta: zoom }, 400);
    }
  }, [seciliSinir, odak, zoom]);

  const odakla = (c: Coordinate) =>
    mapRef.current?.animateToRegion({ ...c, latitudeDelta: 0.008, longitudeDelta: 0.008 }, 400);

  const secili = app.bulusmaNoktasi;
  const renk = (s: RiskSinifi | null) => (s ? colors.risk[s] : SINIFSIZ_RENK);

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <View style={styles.header}>
        <View style={{ flex: 1 }}>
          <AppText variant="overline" color={colors.primary}>
            {ilce.ad} · İstanbul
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
          onPress={() => setDokunulan(null)}
        >
          {(sinirlar.data ?? []).map((s) => {
            const seciliMi = s.mahalleId === mahalle.id;
            return (
              <Polygon
                key={s.mahalleId}
                coordinates={s.halkalar[0]}
                holes={s.halkalar.slice(1)}
                fillColor={saydam(renk(s.riskSinifi), seciliMi ? 0.55 : 0.32)}
                strokeColor={seciliMi ? colors.navy : saydam(colors.navy, 0.35)}
                strokeWidth={seciliMi ? 3 : 1}
                zIndex={seciliMi ? 2 : 1}
                tappable
                onPress={() => setDokunulan(s)}
              />
            );
          })}

          {mahalle.merkez && (
            <Marker coordinate={mahalle.merkez} title={mahalle.ad} description="Mahalle merkezi">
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
                description={a.demo ? 'Temsili konum (demo)' : a.mahalleAd}
                pinColor={secili?.id === a.id ? colors.primary : colors.navy}
              />
            ))}
        </MapView>

        {dokunulan && (
          <View style={styles.mapNote}>
            <View style={[styles.legendDot, { backgroundColor: renk(dokunulan.riskSinifi) }]} />
            <AppText variant="caption">
              {dokunulan.ad}
              {dokunulan.riskSinifi
                ? ` · ${RISK_ETIKET[dokunulan.riskSinifi]} (${dokunulan.riskSinifi}/5)`
                : ' · sınıf yok'}
            </AppText>
          </View>
        )}
        {!dokunulan && !mahalle.merkez && (
          <View style={styles.mapNote}>
            <AppText variant="caption">Mahalle sınırı şimdilik yalnızca pilot ilçelerde var.</AppText>
          </View>
        )}
      </View>

      {(sinirlar.data?.length ?? 0) > 0 && (
        <View style={styles.legend}>
          <AppText variant="caption" color={colors.textMuted} style={{ marginRight: 6 }}>
            Göreli risk
          </AppText>
          {([1, 2, 3, 4, 5] as RiskSinifi[]).map((s) => (
            <View key={s} style={styles.legendItem}>
              <View style={[styles.legendDot, { backgroundColor: colors.risk[s] }]} />
              <AppText variant="caption" color={colors.textMuted}>
                {s}
              </AppText>
            </View>
          ))}
          <AppText variant="caption" color={colors.textSubtle} style={{ marginLeft: 'auto' }}>
            Sınırlar: © OpenStreetMap
          </AppText>
        </View>
      )}

      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <RiskCard mahalleAdi={mahalle.ad} risk={risk.data} loading={risk.loading} error={risk.error} />

        <View style={styles.sectionRow}>
          <AppText variant="h3">Toplanma alanları</AppText>
          {alanlar.data?.some((a) => a.demo) && <Badge label="Temsili" />}
        </View>
        <AppText variant="bodySm" color={colors.textMuted} style={{ marginBottom: spacing.sm }}>
          Mahalle merkezine en yakın alanlar. Birini hanenizin buluşma noktası olarak seçin. Mesafeler kuş
          uçuşudur; yürüme rotası sonraki sürümde.
        </AppText>

        {alanlar.loading && (
          <Card>
            <AppText variant="body">Yükleniyor…</AppText>
          </Card>
        )}
        {alanlar.error && (
          <Card tone="info">
            <AppText variant="body">{alanlar.error}</AppText>
            <Button title="Tekrar dene" variant="link" onPress={alanlar.reload} />
          </Card>
        )}

        {alanlar.data?.length === 0 && (
          <Card tone="info">
            <AppText variant="body">
              {ilce.pilot
                ? 'Bu mahalle için toplanma alanı verisi henüz yok.'
                : 'Toplanma alanı verisi şimdilik yalnızca pilot ilçelerde (Kadıköy, Maltepe) var.'}
            </AppText>
          </Card>
        )}

        {alanlar.data?.map((a) => {
          const seciliMi = secili?.id === a.id;
          const mesafe = a.mesafeM !== null ? mesafeYazi(a.mesafeM) : null;
          const komsu = a.mahalleId !== mahalle.id ? `${a.mahalleAd} Mah.` : null;
          return (
            <Card key={a.id} style={[styles.area, seciliMi ? styles.areaSecili : {}]}>
              <Pressable style={{ flex: 1 }} onPress={() => a.konum && odakla(a.konum)}>
                <AppText variant="h3">{a.ad}</AppText>
                <AppText variant="bodySm" color={colors.textMuted}>
                  {[mesafe, komsu, a.alanM2 ? `${sayiYazi(a.alanM2)} m²` : 'Alan bilgisi yok']
                    .filter(Boolean)
                    .join(' · ')}
                </AppText>
                {a.adres && (
                  <AppText variant="caption" color={colors.textSubtle} numberOfLines={1}>
                    {a.adres}
                  </AppText>
                )}
              </Pressable>
              <Pressable
                onPress={() => app.bulusmaSec(seciliMi ? null : a)}
                style={[styles.pick, seciliMi && styles.pickOn]}
                accessibilityRole="button"
                accessibilityLabel={seciliMi ? 'Buluşma noktası seçimini kaldır' : 'Buluşma noktası yap'}
              >
                <Feather
                  name={seciliMi ? 'check' : 'flag'}
                  size={16}
                  color={seciliMi ? colors.textOnDark : colors.primary}
                />
                <AppText
                  variant="label"
                  color={seciliMi ? colors.textOnDark : colors.primary}
                  style={{ marginLeft: 6 }}
                >
                  {seciliMi ? 'Buluşma noktam' : 'Seç'}
                </AppText>
              </Pressable>
            </Card>
          );
        })}

        {alanlar.data?.some((a) => !a.demo) && (
          <AppText variant="caption" color={colors.textSubtle} style={{ marginTop: spacing.xs }}>
            Kaynak: {[...new Set(alanlar.data.map((a) => a.kaynak))].join('; ')}. Bazı konum ve alanlar
            OpenStreetMap'ten eşleştirildi (© OpenStreetMap). Liste güncel olmayabilir; alanınızı e-Devlet'teki
            "Afet ve Acil Durum Toplanma Alanı Sorgulama" hizmetinden (AFAD) doğrulayın.
          </AppText>
        )}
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
    height: 280,
    marginHorizontal: spacing.screen,
    borderRadius: radius.lg,
    overflow: 'hidden',
    backgroundColor: colors.surfaceMint,
  },
  mapNote: {
    position: 'absolute',
    left: 10,
    bottom: 10,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: colors.surface,
    borderRadius: radius.sm,
    paddingHorizontal: 10,
    paddingVertical: 5,
  },
  legend: {
    flexDirection: 'row',
    alignItems: 'center',
    marginHorizontal: spacing.screen,
    marginTop: spacing.xs,
    gap: 8,
  },
  legendItem: { flexDirection: 'row', alignItems: 'center', gap: 3 },
  legendDot: { width: 10, height: 10, borderRadius: 5 },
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
