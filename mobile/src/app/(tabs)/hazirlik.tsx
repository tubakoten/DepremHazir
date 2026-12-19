import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { Feather } from '@expo/vector-icons';
import { AppText, Badge, Card, Screen } from '@/components';
import { KisiselPlanKartlari } from '@/components/KisiselPlanKartlari';
import { DATA_SOURCE } from '@/data/config';
import { Button } from '@/components/Button';
import type { Adim, AdimId } from '@/lib/plan';
import { useApp } from '@/state/AppState';
import { colors, radius, spacing } from '@/theme';

/** Hazırlık sekmesi — 8 adımlı plan + afet çantası kontrol listesi. */
export default function Hazirlik() {
  const app = useApp();
  const { plan, canta } = app;
  const [takipAcik, setTakipAcik] = useState(false);
  const kod = app.mahalle?.uavtKodu;
  const profil = app.household;
  const hazir = DATA_SOURCE === 'api' && profil && kod;

  const adimaBas = (a: Adim & { tamam: boolean }) => {
    if (a.elle) return app.adimToggle(a.id);
    const hedef: Partial<Record<AdimId, () => void>> = {
      hane: () => router.push({ pathname: '/kurulum/hane', params: { donus: '/hazirlik' } }),
      bulusma: () => router.navigate('/harita'),
      canta: () => {}, // çanta aşağıda
    };
    hedef[a.id]?.();
  };

  return (
    <Screen>
      <View style={{ paddingTop: spacing.md }}>
        <AppText variant="overline" color={colors.primary}>
          Hazırlık planınız
        </AppText>
        {hazir && (
          <KisiselPlanKartlari key={kod + JSON.stringify(profil)} kod={kod} profil={profil} />
        )}
        <AppText variant="h1" style={{ marginTop: 4 }}>
          {plan.tamamSayisi} / {plan.adimlar.length} adım
        </AppText>
        <View style={styles.track}>
          <View style={[styles.fill, { width: `${plan.yuzde}%` }]} />
        </View>
        <AppText variant="body" color={colors.textMuted} style={{ marginBottom: spacing.xl }}>
          {app.household
            ? 'Plan hanenizin ihtiyaçlarına göre kişiselleştirildi.'
            : 'Hanenizi tanıttığınızda plan size özel hâle gelir.'}
        </AppText>
      </View>

      {hazir && (
        <Button title={takipAcik ? 'Adım takibini gizle' : 'Adım takibini aç'} variant="secondary"
          onPress={() => setTakipAcik(!takipAcik)} />
      )}
      {(!hazir || takipAcik) && plan.adimlar.map((a) => (
        <Card key={a.id} onPress={() => adimaBas(a)} style={styles.step}>
          <View style={[styles.check, a.tamam && styles.checkOn]}>
            {a.tamam && <Feather name="check" size={18} color={colors.textOnDark} />}
          </View>
          <View style={{ flex: 1, marginLeft: spacing.md }}>
            <AppText variant="h3" color={a.tamam ? colors.textMuted : colors.text} style={a.tamam && styles.strike}>
              {a.baslik}
            </AppText>
            <AppText variant="bodySm" color={colors.textMuted}>
              {a.aciklama}
            </AppText>
            <AppText variant="caption" color={colors.primary} style={{ marginTop: 4 }}>
              {a.elle ? (a.tamam ? 'Tamamlandı · geri almak için dokunun' : 'Yaptığınızda işaretleyin') : a.sure}
            </AppText>
          </View>
          {!a.elle && a.id !== 'canta' && <Feather name="chevron-right" size={20} color={colors.textMuted} />}
        </Card>
      ))}

      {/* Çanta */}
      <View style={styles.sectionRow}>
        <AppText variant="h2">Afet çantam</AppText>
        <AppText variant="label" color={colors.primary}>
          {canta.hazir}/{canta.kalemler.length} hazır
        </AppText>
      </View>
      <AppText variant="bodySm" color={colors.textMuted} style={{ marginBottom: spacing.md }}>
        Kaynak: AFAD afet ve acil durum çantası önerileri.
      </AppText>

      <Card padded={false}>
        {canta.kalemler.map((k, i) => {
          const on = !!app.cantaIsaretli[k.id];
          return (
            <Pressable
              key={k.id}
              onPress={() => app.cantaToggle(k.id)}
              accessibilityRole="checkbox"
              accessibilityState={{ checked: on }}
              style={[styles.item, i > 0 && styles.itemBorder]}
            >
              <View style={[styles.box, on && styles.checkOn]}>
                {on && <Feather name="check" size={16} color={colors.textOnDark} />}
              </View>
              <View style={{ flex: 1, marginLeft: spacing.md }}>
                <AppText variant="bodyMedium" style={on && styles.strike}>
                  {k.ad}
                </AppText>
                {k.not && (
                  <AppText variant="caption" color={colors.textMuted}>
                    {k.not}
                  </AppText>
                )}
              </View>
              {k.ozel && <Badge label="Size özel" />}
            </Pressable>
          );
        })}
      </Card>
    </Screen>
  );
}

const styles = StyleSheet.create({
  track: {
    height: 8,
    borderRadius: 4,
    backgroundColor: '#E1E7EE',
    marginVertical: spacing.md,
    overflow: 'hidden',
  },
  fill: { height: 8, backgroundColor: colors.primary, borderRadius: 4 },
  step: { flexDirection: 'row', alignItems: 'center', marginBottom: spacing.sm, padding: spacing.md },
  check: {
    width: 30,
    height: 30,
    borderRadius: 15,
    borderWidth: 2,
    borderColor: colors.borderStrong,
    alignItems: 'center',
    justifyContent: 'center',
  },
  checkOn: { backgroundColor: colors.primary, borderColor: colors.primary },
  strike: { textDecorationLine: 'line-through' },
  sectionRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: spacing.xl,
    marginBottom: 4,
  },
  item: { flexDirection: 'row', alignItems: 'center', padding: spacing.md },
  itemBorder: { borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border },
  box: {
    width: 26,
    height: 26,
    borderRadius: radius.sm - 3,
    borderWidth: 2,
    borderColor: colors.borderStrong,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
