import { useMemo, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { router, useLocalSearchParams, type Href } from 'expo-router';
import {
  AppHeader,
  AppText,
  Badge,
  Button,
  Card,
  DemoBadge,
  Screen,
  SelectField,
  SourceBox,
  StepProgress,
} from '@/components';
import { konumRepo } from '@/data/repositories';
import { useAsync } from '@/lib/utils';
import { useApp } from '@/state/AppState';
import { colors, spacing } from '@/theme';

/**
 * Figma 4 & 5 — İlk kurulum 1/3 · Konum
 * ?donus=/profil gibi bir parametreyle açılırsa (konumu değiştir), kaydedince oraya döner.
 */
export default function KonumSec() {
  const { donus } = useLocalSearchParams<{ donus?: string }>();
  const app = useApp();
  const [ilceId, setIlceId] = useState<string | null>(app.ilce?.id ?? null);
  const [mahalleId, setMahalleId] = useState<string | null>(app.mahalle?.id ?? null);

  const ilceler = useAsync(() => konumRepo.ilceler(), []);
  const mahalleler = useAsync(
    () => (ilceId ? konumRepo.mahalleler(ilceId) : Promise.resolve([])),
    [ilceId],
  );

  const ilceSecenek = useMemo(
    () =>
      [...(ilceler.data ?? [])]
        .sort((a, b) => a.ad.localeCompare(b.ad, 'tr'))
        .map((i) => ({ value: i.id, label: i.ad, hint: i.pilot ? 'Pilot ilçe · toplanma alanları var' : undefined })),
    [ilceler.data],
  );
  const mahalleSecenek = useMemo(
    () =>
      [...(mahalleler.data ?? [])]
        .sort((a, b) => a.ad.localeCompare(b.ad, 'tr'))
        .map((m) => ({ value: m.id, label: m.ad })),
    [mahalleler.data],
  );

  const ilce = ilceler.data?.find((i) => i.id === ilceId) ?? null;
  const mahalle = mahalleler.data?.find((m) => m.id === mahalleId) ?? null;
  const mahalleYok = !!ilceId && !mahalleler.loading && mahalleSecenek.length === 0;

  const devam = () => {
    if (!ilce || !mahalle) return;
    app.konumSec(ilce, mahalle);
    if (donus) router.dismissTo(donus as Href);
    else router.push('/kurulum/hane');
  };

  return (
    <Screen
      footer={
        <Button
          title={donus ? 'Konumu kaydet' : 'Hane kurulumuna devam et'}
          arrow={!donus}
          disabled={!mahalle}
          onPress={devam}
        />
      }
    >
      <AppHeader back />
      <DemoBadge style={{ marginBottom: spacing.lg }} />
      {!donus && <StepProgress step={1} label="Konum" />}

      <AppText variant="h1">Mahallenizi seçin.</AppText>
      <AppText variant="body" color={colors.textMuted} style={{ marginTop: spacing.sm, marginBottom: spacing.xl, fontSize: 17 }}>
        Hazırlık yolculuğunuzun başlangıç noktası. Açık adres istemiyoruz; cihaz konumunu kullanmıyoruz.
      </AppText>

      <Card tone="mint" style={styles.city}>
        <View>
          <AppText variant="body" color={colors.textMuted}>
            Şehir
          </AppText>
          <AppText variant="h2" style={{ fontSize: 22 }}>
            İstanbul
          </AppText>
        </View>
        <Badge label={`${ilceler.data?.length ?? 39} ilçe`} tone="white" />
      </Card>

      {ilceler.error ? (
        <Card tone="info" style={{ marginBottom: spacing.lg }}>
          <AppText variant="body">{ilceler.error}</AppText>
          <Button title="Tekrar dene" variant="link" onPress={ilceler.reload} />
        </Card>
      ) : (
        <SelectField
          label="İlçe"
          placeholder="İlçenizi seçin"
          options={ilceSecenek}
          value={ilceId}
          loading={ilceler.loading}
          onChange={(v) => {
            setIlceId(v);
            setMahalleId(null);
          }}
        />
      )}

      <SelectField
        label="Mahalle"
        placeholder={ilceId ? 'Mahallenizi seçin' : 'Önce ilçe seçin'}
        options={mahalleSecenek}
        value={mahalleId}
        disabled={!ilceId || mahalleYok}
        loading={!!ilceId && mahalleler.loading}
        onChange={setMahalleId}
      />

      {mahalleYok && (
        <Card tone="info" style={{ marginBottom: spacing.lg }}>
          <AppText variant="body">
            {ilce?.ad} için mahalle listesi demo veride yok (gerçek veri API modunda gelir). Şimdilik
            pilot ilçelerden birini seçin: <AppText variant="bodyMedium">Kadıköy</AppText> veya{' '}
            <AppText variant="bodyMedium">Maltepe</AppText>.
          </AppText>
        </Card>
      )}

      <SourceBox
        kaynak={konumRepo.kaynak}
        ek="Başarıyla alınan konum verileri çevrimdışı kullanım için bu cihazda önbelleğe alınır."
      />
    </Screen>
  );
}

const styles = StyleSheet.create({
  city: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: spacing.xl,
  },
});
