import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import {
  AppHeader,
  AppText,
  Button,
  Card,
  DemoBadge,
  HeroIllustration,
  Screen,
  SegmentedControl,
  TextField,
} from '@/components';
import { DEMO_SIFRE, epostaHatasi, sifreHatasi } from '@/lib/utils';
import { useApp } from '@/state/AppState';
import { colors, radius, spacing } from '@/theme';

type Mod = 'kayit' | 'giris';

/** Figma 2 & 3 — Kayıt ol / Giriş yap (tek ekran, sekmeli) */
export default function Giris() {
  const params = useLocalSearchParams<{ mod?: Mod }>();
  const [mod, setMod] = useState<Mod>(params.mod === 'giris' ? 'giris' : 'kayit');
  const { kayitOl, girisYap } = useApp();

  const [ad, setAd] = useState('');
  const [eposta, setEposta] = useState('');
  const [sifre, setSifre] = useState('');
  const [sifre2, setSifre2] = useState('');
  const [denendi, setDenendi] = useState(false);

  const hatalar = {
    ad: mod === 'kayit' && ad.trim().length < 2 ? 'Kurgu bir ad soyad girin.' : null,
    eposta: epostaHatasi(eposta),
    sifre: sifreHatasi(sifre),
    sifre2: mod === 'kayit' && sifre2 !== sifre ? 'Şifreler eşleşmiyor.' : null,
  };
  const gecerli = !Object.values(hatalar).some(Boolean);
  const goster = (h: string | null) => (denendi ? h : null);

  const gonder = () => {
    setDenendi(true);
    if (!gecerli) return;
    const e = eposta.trim().toLocaleLowerCase('tr');
    if (mod === 'kayit') kayitOl({ adSoyad: ad.trim(), eposta: e });
    else girisYap(e);
    router.replace('/'); // index.tsx durumu okuyup doğru ekrana yönlendirir
  };

  const ornekDoldur = () => {
    if (mod === 'kayit') setAd('Deniz Yılmaz');
    setEposta('deniz@example.com');
    setSifre(DEMO_SIFRE);
    setSifre2(DEMO_SIFRE);
  };

  return (
    <Screen>
      <AppHeader back />
      <DemoBadge style={{ marginBottom: spacing.lg }} />

      <View style={styles.banner}>
        <AppText variant="h3" color={colors.primaryOnSoft} style={{ flex: 1, lineHeight: 28 }}>
          Bir evden başlayıp bir şehre yayılan hazırlık.
        </AppText>
        <View style={styles.bannerArt}>
          <HeroIllustration width={150} height={76} />
        </View>
      </View>

      <SegmentedControl<Mod>
        value={mod}
        onChange={(m) => {
          setMod(m);
          setDenendi(false);
        }}
        options={[
          { value: 'kayit', label: 'Kayıt ol' },
          { value: 'giris', label: 'Giriş yap' },
        ]}
      />

      <AppText variant="h1" style={{ marginTop: spacing.xl }}>
        {mod === 'kayit' ? 'Birlikte hazırlanalım.' : 'Yeniden merhaba.'}
      </AppText>
      <AppText variant="body" color={colors.textMuted} style={{ marginTop: spacing.sm, marginBottom: spacing.lg }}>
        {mod === 'kayit'
          ? 'Kurgu bilgilerinizle hazırlık yolculuğuna başlayın. '
          : 'Simüle giriş için örnek bilgiler kullanın. Kayıtlı bir hesap aranmaz. '}
        E-posta için yalnızca <AppText variant="bodyMedium" color={colors.textMuted}>@example.com</AppText>{' '}
        kullanın. Örnek şifre:{' '}
        <AppText variant="bodyMedium" color={colors.text} onPress={ornekDoldur}>
          {DEMO_SIFRE}
        </AppText>
      </AppText>

      <Card style={{ padding: spacing.xl }}>
        {mod === 'kayit' && (
          <TextField
            label="Ad soyad (kurgu)"
            value={ad}
            onChangeText={setAd}
            placeholder="Deniz Yılmaz"
            autoComplete="off"
            textContentType="none"
            error={goster(hatalar.ad)}
          />
        )}
        <TextField
          label="Demo e-posta"
          value={eposta}
          onChangeText={setEposta}
          placeholder="deniz@example.com"
          keyboardType="email-address"
          autoCapitalize="none"
          autoCorrect={false}
          autoComplete="off"
          textContentType="none"
          error={goster(hatalar.eposta)}
        />
        <TextField
          label="Demo şifre"
          value={sifre}
          onChangeText={setSifre}
          password
          placeholder="••••••••"
          autoComplete="off"
          textContentType="none"
          error={goster(hatalar.sifre)}
        />
        {mod === 'kayit' && (
          <TextField
            label="Demo şifre tekrar"
            value={sifre2}
            onChangeText={setSifre2}
            password
            placeholder="••••••••"
            autoComplete="off"
            textContentType="none"
            error={goster(hatalar.sifre2)}
          />
        )}

        {mod === 'giris' && (
          <Pressable onPress={ornekDoldur} style={{ marginBottom: spacing.lg }} hitSlop={8}>
            <AppText variant="label" color={colors.primary}>
              Şifremi unuttum
            </AppText>
            <AppText variant="caption" color={colors.textMuted}>
              Demo: örnek bilgileri doldurur.
            </AppText>
          </Pressable>
        )}

        <Button title={mod === 'kayit' ? 'Demo kayıt oluştur' : 'Demo giriş yap'} onPress={gonder} />
      </Card>

      <Pressable
        onPress={() => setMod(mod === 'kayit' ? 'giris' : 'kayit')}
        style={{ marginTop: spacing.xl, alignItems: 'center' }}
        hitSlop={8}
      >
        <AppText variant="label" color={colors.primary}>
          {mod === 'kayit' ? 'Zaten demo kaydınız var mı? Giriş yapın' : 'İlk kez mi buradasınız? Demo kayıt oluşturun'}
        </AppText>
      </Pressable>
    </Screen>
  );
}

const styles = StyleSheet.create({
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.surfaceMint,
    borderRadius: radius.lg,
    paddingLeft: spacing.xl,
    marginBottom: spacing.lg,
    overflow: 'hidden',
    minHeight: 110,
  },
  bannerArt: { alignSelf: 'flex-end' },
});
