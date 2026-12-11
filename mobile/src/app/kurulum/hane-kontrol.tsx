import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Redirect, router, useLocalSearchParams, type Href } from 'expo-router';
import { Feather } from '@expo/vector-icons';
import { AppHeader, AppText, Badge, Button, Card, Screen, StepProgress } from '@/components';
import type { HouseholdBooleanField, HouseholdProfile, PetType } from '@/data/types';
import { eksikAlanSayisi, HANE_SORULARI, PET_ETIKET } from '@/lib/hane';
import { useApp } from '@/state/AppState';
import { colors, radius, spacing } from '@/theme';

/**
 * 2/3 · Hane kontrolü (Figma'da yok — çıkarılan bilgiyi kullanıcıya onaylatma adımı).
 * Şema ilkesi: null alan = "bilinmiyor" → burada sorulur. Kullanıcı "Emin değilim" derse null kalır.
 * kaynak === 'form' ise yapay zekâ kullanılmadı; tüm alanlar boş gelir, kullanıcı doldurur.
 */
export default function HaneKontrol() {
  const { donus } = useLocalSearchParams<{ donus?: string }>();
  const app = useApp();
  const taslak = app.taslakHane;
  const [p, setP] = useState<HouseholdProfile | null>(taslak?.profil ?? null);

  if (!p || !taslak) return <Redirect href="/kurulum/hane" />;

  const formMu = taslak.kaynak === 'form';
  const eksik = eksikAlanSayisi(p);
  const setAlan = (alan: HouseholdBooleanField, v: boolean | null) => setP({ ...p, [alan]: v });

  const togglePet = (pet: PetType) => {
    const mevcut = p.pets ?? [];
    const yeni = mevcut.includes(pet) ? mevcut.filter((x) => x !== pet) : [...mevcut, pet];
    setP({ ...p, pets: yeni });
  };

  const onayla = () => {
    app.haneOnayla(p);
    if (donus) router.dismissTo(donus as Href);
    else router.push('/kurulum/ozet');
  };

  // Model kullanıldıysa: önce sorulması gerekenler (null), sonra metinden bulunanlar
  const sirali = formMu
    ? HANE_SORULARI
    : [...HANE_SORULARI].sort((a, b) => Number(p[a.alan] !== null) - Number(p[b.alan] !== null));

  return (
    <Screen footer={<Button title="Bilgileri onayla" arrow onPress={onayla} />}>
      <AppHeader back />
      {!donus && <StepProgress step={2} label={formMu ? 'Hane · Form' : 'Hane · Kontrol'} />}

      <AppText variant="h2">{formMu ? 'Hanenizi tanıyalım.' : 'Doğru anlamış mıyız?'}</AppText>
      <AppText variant="body" color={colors.textMuted} style={{ marginTop: spacing.xs, marginBottom: spacing.lg }}>
        {formMu
          ? 'Soruları yanıtlayın. Emin olmadığınız soruyu "Emin değilim" olarak bırakabilirsiniz.'
          : `Metninizden çıkardıklarımızı kontrol edin. ${
              eksik > 0
                ? `${eksik} konu metinde geçmiyor; planınızın eksik kalmaması için yanıtlayın.`
                : 'Gerekirse düzeltin.'
            }`}
      </AppText>

      {taslak.uyarilar.map((u) => (
        <Card key={u} tone="info" style={styles.uyari}>
          <Feather name="alert-circle" size={18} color={colors.warning} />
          <AppText variant="bodySm" style={{ flex: 1, marginLeft: spacing.xs }}>
            {u}
          </AppText>
        </Card>
      ))}

      {/* Kişi sayısı */}
      <Card style={styles.block}>
        <Header label="Evde sürekli yaşayan kişi sayısı" bilinmiyor={p.household_size === null} formMu={formMu} />
        <View style={styles.chips}>
          {[1, 2, 3, 4, 5, 6].map((n) => (
            <Chip
              key={n}
              label={n === 6 ? '6+' : String(n)}
              secili={n === 6 ? (p.household_size ?? 0) >= 6 : p.household_size === n}
              onPress={() => setP({ ...p, household_size: n })}
            />
          ))}
        </View>
      </Card>

      {/* Evet / Hayır alanları */}
      {sirali.map((s) => {
        const v = p[s.alan];
        return (
          <Card key={s.alan} style={styles.block}>
            <Header label={v === null || formMu ? s.soru : s.etiket} bilinmiyor={v === null} formMu={formMu} />
            <View style={styles.chips}>
              <Chip label="Evet" secili={v === true} onPress={() => setAlan(s.alan, true)} />
              <Chip label="Hayır" secili={v === false} onPress={() => setAlan(s.alan, false)} />
              <Chip label="Emin değilim" secili={v === null} onPress={() => setAlan(s.alan, null)} soluk />
            </View>
          </Card>
        );
      })}

      {/* Evcil hayvan */}
      <Card style={styles.block}>
        <Header label="Evcil hayvan" bilinmiyor={p.pets === null} formMu={formMu} />
        <View style={styles.chips}>
          {(Object.keys(PET_ETIKET) as PetType[]).map((pet) => (
            <Chip key={pet} label={PET_ETIKET[pet]} secili={!!p.pets?.includes(pet)} onPress={() => togglePet(pet)} />
          ))}
          <Chip label="Yok" secili={p.pets?.length === 0} onPress={() => setP({ ...p, pets: [] })} />
        </View>
      </Card>

      {/* Kat */}
      <Card style={styles.block}>
        <Header label="Oturduğunuz kat" bilinmiyor={p.floor === null} formMu={formMu} />
        <View style={styles.chips}>
          {[
            { l: 'Zemin', v: 0 },
            { l: '1–3', v: 2 },
            { l: '4–7', v: 5 },
            { l: '8+', v: 8 },
          ].map((k) => (
            <Chip
              key={k.l}
              label={k.l}
              secili={p.floor !== null && katGrubu(p.floor) === k.v}
              onPress={() => setP({ ...p, floor: k.v })}
            />
          ))}
        </View>
      </Card>
    </Screen>
  );
}

function katGrubu(f: number) {
  if (f <= 0) return 0;
  if (f <= 3) return 2;
  if (f <= 7) return 5;
  return 8;
}

function Header({ label, bilinmiyor, formMu }: { label: string; bilinmiyor: boolean; formMu: boolean }) {
  return (
    <View style={styles.header}>
      <AppText variant="label" style={{ flex: 1 }}>
        {label}
      </AppText>
      {/* Form modunda rozet yok: hepsi kullanıcıdan gelecek */}
      {!formMu && (bilinmiyor ? <Badge label="Sorulacak" /> : <Badge label="Metinden" tone="white" />)}
    </View>
  );
}

function Chip({
  label,
  secili,
  onPress,
  soluk,
}: {
  label: string;
  secili: boolean;
  onPress: () => void;
  soluk?: boolean;
}) {
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityState={{ selected: secili }}
      style={[styles.chip, secili && (soluk ? styles.chipSoluk : styles.chipSecili)]}
    >
      <AppText variant="label" color={secili && !soluk ? colors.textOnDark : colors.text}>
        {label}
      </AppText>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  block: { marginBottom: spacing.sm, padding: spacing.md },
  uyari: { flexDirection: 'row', alignItems: 'flex-start', marginBottom: spacing.sm, padding: spacing.md },
  header: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs, marginBottom: spacing.sm },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs },
  chip: {
    paddingHorizontal: 16,
    height: 40,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.borderStrong,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.surface,
  },
  chipSecili: { backgroundColor: colors.primary, borderColor: colors.primary },
  chipSoluk: { backgroundColor: colors.surfaceInfo, borderColor: colors.border },
});
