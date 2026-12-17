import { useEffect, useMemo, useRef, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import MapView, { Marker, Polygon, Polyline } from 'react-native-maps';
import { router } from 'expo-router';
import { Feather } from '@expo/vector-icons';
import { AppText, Badge, Button, Card, RISK_ETIKET, RiskCard, SegmentedControl } from '@/components';
import { ApiError } from '@/data/http';
import { konumRepo, riskRepo, toplanmaRepo } from '@/data/repositories';
import type { Coordinate, MahalleSiniri, RiskSinifi, RotaSonucu, ToplanmaAlani } from '@/data/types';
import { tarihYazi, useCevrimdisi } from '@/lib/cevrimdisi';
import { useKullaniciKonumu } from '@/lib/konum';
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
 * Toplanma alanları: API modunda belediye listesi + OSM (#5, #8). Varsayılan: mahalle merkezine en yakın 3 alan.
 * "Konumuma göre": izin yalnızca o an istenir; konum bu ekranın belleğinde kalır, POST ile gider (lib/konum.ts).
 * Sıralama: API yürüme mesafesine göre sıralar (OSM yaya ağı, #21; ölçüm data/processed/rota_olcumu.md).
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
  const cevrimdisi = useCevrimdisi();

  // Sıralama ölçütü: mahalle merkezi (varsayılan) ya da kullanıcının o anki konumu
  const konum = useKullaniciKonumu();
  const [siralama, setSiralama] = useState<'mahalle' | 'konum'>('mahalle');
  const kullanici = siralama === 'konum' && konum.durum === 'hazir' ? konum.konum : null;
  const konumAnahtari = kullanici ? `${kullanici.latitude.toFixed(5)},${kullanici.longitude.toFixed(5)}` : '';
  const alanlar = useAsync(
    () => (kullanici ? toplanmaRepo.yakindakiler(kullanici, mahalle) : toplanmaRepo.mahalledekiler(mahalle)),
    [mahalle.id, konumAnahtari],
  );
  const siralamaSec = (v: 'mahalle' | 'konum') => {
    setSiralama(v);
    if (v === 'konum') konum.iste();
    else {
      konum.birak();
      mahalleyeOdaklan(); // mahalle aynı kaldığı için yukarıdaki effect çalışmaz
    }
  };
  const sinirlar = useAsync(() => konumRepo.sinirlar(ilce.id), [ilce.id]);

  // Yürüme rotası: yalnızca "Konumuma göre" modunda, kullanıcının o anki konumundan. Konum ekranda kalır.
  const [rota, setRota] = useState<{ alanId: string; veri: RotaSonucu | null; hata: string | null } | null>(null);
  useEffect(() => {
    setRota(null); // konum ya da mahalle değişince eski rota silinir
  }, [konumAnahtari, mahalle.id]);
  const rotaIste = async (a: ToplanmaAlani) => {
    if (!kullanici) return;
    setRota({ alanId: a.id, veri: null, hata: null });
    try {
      const veri = await toplanmaRepo.yuruyusRotasi(kullanici, a);
      setRota({ alanId: a.id, veri, hata: null });
      mapRef.current?.fitToCoordinates(veri.cizgi, {
        edgePadding: { top: 60, right: 40, bottom: 60, left: 40 },
        animated: true,
      });
    } catch (e) {
      setRota({ alanId: a.id, veri: null, hata: e instanceof ApiError ? e.message : 'Rota alınamadı.' });
    }
  };

  const seciliSinir = useMemo(
    () => sinirlar.data?.find((s) => s.mahalleId === mahalle.id) ?? null,
    [sinirlar.data, mahalle.id],
  );

  // Sınırı varsa sınırına sığdır, yoksa merkeze odaklan
  const mahalleyeOdaklan = () => {
    if (seciliSinir) {
      mapRef.current?.fitToCoordinates(seciliSinir.halkalar[0], {
        edgePadding: { top: 40, right: 40, bottom: 40, left: 40 },
        animated: true,
      });
    } else {
      mapRef.current?.animateToRegion({ ...odak, latitudeDelta: zoom, longitudeDelta: zoom }, 400);
    }
  };

  // Mahalle değişince mahalleye odaklan
  useEffect(() => {
    setDokunulan(null);
    mahalleyeOdaklan();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [seciliSinir, odak, zoom]);

  // Konuma göre sıralanınca haritayı kullanıcı + en yakın alanlara sığdır
  useEffect(() => {
    if (!kullanici || !alanlar.data) return;
    const noktalar = [kullanici, ...alanlar.data.flatMap((a) => (a.konum ? [a.konum] : []))];
    if (noktalar.length === 1) {
      mapRef.current?.animateToRegion({ ...kullanici, latitudeDelta: 0.02, longitudeDelta: 0.02 }, 400);
    } else {
      mapRef.current?.fitToCoordinates(noktalar, {
        edgePadding: { top: 50, right: 50, bottom: 50, left: 50 },
        animated: true,
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [konumAnahtari, alanlar.data]);

  const odakla = (c: Coordinate) =>
    mapRef.current?.animateToRegion({ ...c, latitudeDelta: 0.008, longitudeDelta: 0.008 }, 400);

  const secili = app.bulusmaNoktasi;

  // Haritadaki pinler: dokununca buluşma noktası olur; seçili alanın balonu açık, diğerleri kapalı kalır
  const pinRef = useRef<Record<string, InstanceType<typeof Marker> | null>>({});
  useEffect(() => {
    for (const [id, pin] of Object.entries(pinRef.current)) {
      if (!pin) continue;
      if (secili?.id === id) pin.showCallout();
      else pin.hideCallout();
    }
  }, [secili?.id, alanlar.data]);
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
          {kullanici && (
            <Marker coordinate={kullanici} title="Konumunuz" anchor={{ x: 0.5, y: 0.5 }} zIndex={10}>
              <View style={styles.userDot} />
            </Marker>
          )}
          {(alanlar.data ?? [])
            .filter((a): a is ToplanmaAlani & { konum: Coordinate } => a.konum !== null)
            .map((a) => (
              <Marker
                key={a.id}
                ref={(r) => {
                  pinRef.current[a.id] = r;
                }}
                coordinate={a.konum}
                title={a.ad}
                description={a.demo ? 'Temsili konum (demo)' : a.mahalleAd}
                pinColor={secili?.id === a.id ? colors.primary : colors.navy}
                onPress={() => app.bulusmaSec(a)}
                onCalloutPress={() => app.bulusmaSec(a)}
              />
            ))}
          {rota?.veri && (
            <Polyline coordinates={rota.veri.cizgi} strokeColor={colors.primary} strokeWidth={4} zIndex={5} />
          )}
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
        {cevrimdisi.onbellektenGosteriliyor && (
          <Card tone="info" style={{ marginBottom: spacing.md }}>
            <AppText variant="label">İnternet yok · cihazdaki kayıt gösteriliyor</AppText>
            <AppText variant="bodySm" color={colors.textMuted}>
              {cevrimdisi.enEskiKayit ? `Son güncelleme: ${tarihYazi(cevrimdisi.enEskiKayit)}. ` : ''}
              Harita zemini görünmeyebilir; toplanma alanına gitmek için aşağıdaki ad ve adresi kullanın.
            </AppText>
          </Card>
        )}
        <RiskCard mahalleAdi={mahalle.ad} risk={risk.data} loading={risk.loading} error={risk.error} />

        <View style={styles.sectionRow}>
          <AppText variant="h3">Toplanma alanları</AppText>
          {alanlar.data?.some((a) => a.demo) && <Badge label="Temsili" />}
        </View>
        <View style={{ marginBottom: spacing.sm }}>
          <SegmentedControl
            options={[
              { value: 'mahalle', label: 'Mahalleme göre' },
              { value: 'konum', label: 'Konumuma göre' },
            ]}
            value={siralama}
            onChange={siralamaSec}
          />
        </View>
        <AppText variant="bodySm" color={colors.textMuted} style={{ marginBottom: spacing.sm }}>
          {kullanici
            ? 'Şu an bulunduğunuz yere en yakın alanlar. Buluşma noktası evinize yakın olmalı: evdeyken seçerseniz en doğrusu bu liste olur.'
            : siralama === 'konum'
              ? 'Konumunuz yalnızca en yakın alanları bulmak için kullanılır; cihazda ve sunucuda saklanmaz.'
              : 'Mahalle merkezine en yakın alanlar. Birini hanenizin buluşma noktası olarak seçin.'}{' '}
          Liste yürüme mesafesine göre sıralı (OpenStreetMap yaya yolları; hesaplanamazsa kuş uçuşu). Rotayı
          haritada görmek için "Konumuma göre" modunda bir alanın altındaki düğmeye dokunun.
        </AppText>

        {siralama === 'konum' && konum.durum === 'aliniyor' && (
          <Card tone="info" style={{ marginBottom: spacing.sm }}>
            <AppText variant="body">Konumunuz alınıyor…</AppText>
          </Card>
        )}
        {siralama === 'konum' && konum.durum === 'izin-yok' && (
          <Card tone="info" style={{ marginBottom: spacing.sm }}>
            <AppText variant="body">
              Konum izni verilmedi. Liste mahalle merkezine göre gösteriliyor.
              {konum.ayarlardanAc ? ' İzni telefonun Ayarlar bölümünden açabilirsiniz.' : ''}
            </AppText>
            <Button
              title={konum.ayarlardanAc ? 'Ayarları aç' : 'Tekrar iste'}
              variant="link"
              onPress={konum.ayarlardanAc ? konum.ayarlariAc : konum.iste}
            />
          </Card>
        )}
        {siralama === 'konum' && konum.durum === 'kapali' && (
          <Card tone="info" style={{ marginBottom: spacing.sm }}>
            <AppText variant="body">
              Telefonunuzda konum servisleri kapalı. Açıp tekrar deneyin; o zamana kadar liste mahalle
              merkezine göre.
            </AppText>
            <Button title="Tekrar dene" variant="link" onPress={konum.iste} />
          </Card>
        )}
        {siralama === 'konum' && konum.durum === 'hata' && (
          <Card tone="info" style={{ marginBottom: spacing.sm }}>
            <AppText variant="body">{konum.mesaj}</AppText>
            <Button title="Tekrar dene" variant="link" onPress={konum.iste} />
          </Card>
        )}
        {kullanici && konum.durum === 'hazir' && (konum.dogrulukM ?? 0) > 150 && (
          <AppText variant="caption" color={colors.textSubtle} style={{ marginBottom: spacing.sm }}>
            Konumunuz yaklaşık (±{mesafeYazi(konum.dogrulukM!)}); sıralama biraz değişebilir.
          </AppText>
        )}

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
              {kullanici
                ? 'Bulunduğunuz yer pilot ilçelerin (Kadıköy, Maltepe) dışında; bölgenizdeki toplanma alanları henüz listemizde yok. Size en yakın alanı e-Devlet\'teki "Afet ve Acil Durum Toplanma Alanı Sorgulama" hizmetinden (AFAD) öğrenebilirsiniz.'
                : ilce.pilot
                  ? 'Bu mahalle için toplanma alanı verisi henüz yok.'
                  : 'Toplanma alanı verisi şimdilik yalnızca pilot ilçelerde (Kadıköy, Maltepe) var.'}
            </AppText>
            {kullanici && (
              <Button title="Mahalleme göre göster" variant="link" onPress={() => siralamaSec('mahalle')} />
            )}
          </Card>
        )}

        {alanlar.data?.map((a) => {
          const seciliMi = secili?.id === a.id;
          // Yürüme mesafesi varsa o (listenin sıralandığı ölçüt), yoksa kuş uçuşu olduğu açıkça yazılır
          const mesafe =
            a.yuruyusM !== null
              ? `Yürüyerek ${mesafeYazi(a.yuruyusM)} · ~${a.yuruyusDk} dk`
              : a.mesafeM !== null
                ? `${mesafeYazi(a.mesafeM)} kuş uçuşu`
                : null;
          // Konuma göre listede alanın mahallesi her zaman yazılır (kullanıcı başka mahallede olabilir)
          const komsu = kullanici || a.mahalleId !== mahalle.id ? `${a.mahalleAd} Mah.` : null;
          return (
            <Card key={a.id} style={[styles.area, seciliMi ? styles.areaSecili : {}]}>
              <View style={{ flex: 1 }}>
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
                {rota?.alanId === a.id && rota.veri && (
                  <AppText variant="bodySm" color={colors.primary}>
                    Yürüyerek {mesafeYazi(rota.veri.yuruyusM)} · yaklaşık {rota.veri.sureDk} dk
                    {rota.veri.kullaniciDugumM > 50 ? ' (konumunuz yol ağına biraz uzak)' : ''}
                  </AppText>
                )}
                {rota?.alanId === a.id && rota.hata && (
                  <AppText variant="caption" color={colors.danger}>
                    {rota.hata}
                  </AppText>
                )}
              </Pressable>
              {kullanici && a.konum && !(rota?.alanId === a.id && rota.veri) && (
                <Button
                  title={rota?.alanId === a.id && !rota.hata ? 'Rota hesaplanıyor…' : 'Yürüyerek yol'}
                  variant="link"
                  disabled={rota?.alanId === a.id && !rota.hata}
                  onPress={() => rotaIste(a)}
                  style={{ minHeight: 40, paddingHorizontal: 0 }}
                />
              )}
              </View>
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
  userDot: {
    width: 18,
    height: 18,
    borderRadius: 9,
    backgroundColor: '#2F80ED',
    borderWidth: 3,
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
