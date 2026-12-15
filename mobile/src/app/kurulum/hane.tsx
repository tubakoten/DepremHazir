import { useState } from 'react';
import { View } from 'react-native';
import { router, useLocalSearchParams, type Href } from 'expo-router';
import {
  AppHeader,
  AppText,
  Button,
  Card,
  DemoBadge,
  Screen,
  StepProgress,
  TextField,
} from '@/components';
import { BOS_PROFIL } from '@/data/mock/haneCikarici';
import { haneRepo, isDemoData } from '@/data/repositories';
import { useApp } from '@/state/AppState';
import { colors, spacing } from '@/theme';

/**
 * Figma 6 — İlk kurulum 2/3 · Hane
 * Serbest metin → haneRepo.cikar() → kontrol ekranı.
 * Mock: kelime kuralları. API: POST /hane/cikar → llm/extract.py (qwen2.5:3b, hibrit v3).
 * Yapay zekâ çalışmazsa "Formla doldur": aynı kontrol ekranı, tüm alanlar boş.
 */
export default function Hane() {
  const { donus } = useLocalSearchParams<{ donus?: string }>();
  const app = useApp();
  const [metin, setMetin] = useState('');
  const [yukleniyor, setYukleniyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);

  const kontroleGit = () =>
    router.push(donus ? { pathname: '/kurulum/hane-kontrol', params: { donus } } : '/kurulum/hane-kontrol');

  const cikar = async () => {
    setYukleniyor(true);
    setHata(null);
    try {
      const sonuc = await haneRepo.cikar(metin.trim());
      app.taslakKaydet({ profil: sonuc.profil, uyarilar: sonuc.uyarilar, kaynak: 'model' });
      kontroleGit();
    } catch (e) {
      setHata(e instanceof Error ? e.message : 'Bilgiler çıkarılamadı.');
    } finally {
      setYukleniyor(false);
    }
  };

  const formlaDoldur = () => {
    app.taslakKaydet({ profil: { ...BOS_PROFIL }, uyarilar: [], kaynak: 'form' });
    kontroleGit();
  };

  const atla = () => {
    if (donus) router.dismissTo(donus as Href);
    else router.push('/kurulum/ozet');
  };

  return (
    <Screen>
      <AppHeader back />
      <DemoBadge style={{ marginBottom: spacing.lg }} />
      {!donus && <StepProgress step={2} label="Hane" />}

      <AppText variant="overline" color={colors.primary}>
        Size özel hazırlık
      </AppText>
      <AppText variant="h2" style={{ marginTop: spacing.xs }}>
        Sizi tanıyalım.
      </AppText>
      <AppText variant="body" color={colors.textMuted} style={{ marginTop: spacing.xs, marginBottom: spacing.lg }}>
        Kimlerle yaşıyorsunuz? Hane üyeleri, evcil hayvanlar ve hazırlık ihtiyaçlarını kendi
        cümlelerinizle anlatın.
      </AppText>

      <Card tone="info" style={{ marginBottom: spacing.xl }}>
        <AppText variant="body">
          {isDemoData
            ? 'Demo analiz · Canlı AI kullanılmaz. '
            : 'Metniniz yalnızca kendi sunucumuzdaki açık kaynak modele gönderilir, kaydedilmez. '}
          Gerçek sağlık bilgisi, adres veya kimlik bilgisi yazmayın. Yalnızca kurgu bilgiler kullanın.
          Onayladığınız hane profili yalnızca bu cihazda saklanır.
        </AppText>
      </Card>

      <TextField
        label="Hanemi anlatıyorum"
        value={metin}
        onChangeText={(t) => {
          setMetin(t);
          if (hata) setHata(null);
        }}
        multiline
        placeholder="Kurgu örnek: Tek başıma yaşıyorum. Bir kedim var."
        maxLength={1000}
        editable={!yukleniyor}
      />

      {hata && (
        <Card tone="info" style={{ marginBottom: spacing.lg, borderLeftWidth: 4, borderLeftColor: colors.danger }}>
          <AppText variant="bodyMedium">{hata}</AppText>
          <AppText variant="bodySm" color={colors.textMuted} style={{ marginTop: 4 }}>
            Aynı bilgileri yapay zekâ olmadan, soruları tek tek yanıtlayarak da girebilirsiniz.
          </AppText>
          <View style={{ flexDirection: 'row', gap: spacing.sm, marginTop: spacing.sm }}>
            <Button title="Formla doldur" variant="secondary" onPress={formlaDoldur} style={{ flex: 1, minHeight: 48 }} />
            <Button title="Tekrar dene" variant="link" onPress={cikar} style={{ flex: 1, minHeight: 48 }} />
          </View>
        </Card>
      )}

      <Button
        title="Bilgileri çıkar ve kontrol et"
        arrow
        loading={yukleniyor}
        disabled={metin.trim().length < 5}
        onPress={cikar}
      />
      {yukleniyor && !isDemoData && (
        <AppText variant="bodySm" color={colors.textMuted} align="center" style={{ marginTop: spacing.sm }}>
          Yapay zekâ hanenizi okuyor… Birkaç saniye sürebilir.
        </AppText>
      )}

      {!hata && (
        <Button title="Formla doldurmak istiyorum" variant="link" onPress={formlaDoldur} style={{ marginTop: spacing.sm }} />
      )}
      <Button title="Şimdilik atla, daha sonra tamamla" variant="link" onPress={atla} />
    </Screen>
  );
}
