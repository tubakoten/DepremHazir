import { useState } from 'react';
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
import { haneRepo, isDemoData } from '@/data/repositories';
import { useApp } from '@/state/AppState';
import { colors, spacing } from '@/theme';

/**
 * Figma 6 — İlk kurulum 2/3 · Hane
 * Serbest metin → haneRepo.cikar() → kontrol ekranı.
 * Mock: kelime kuralları. API: llm/extract.py (qwen2.5:3b, hibrit).
 */
export default function Hane() {
  const { donus } = useLocalSearchParams<{ donus?: string }>();
  const app = useApp();
  const [metin, setMetin] = useState('');
  const [yukleniyor, setYukleniyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);

  const cikar = async () => {
    setYukleniyor(true);
    setHata(null);
    try {
      const profil = await haneRepo.cikar(metin.trim());
      app.taslakKaydet(profil);
      router.push(donus ? { pathname: '/kurulum/hane-kontrol', params: { donus } } : '/kurulum/hane-kontrol');
    } catch (e) {
      setHata(e instanceof Error ? e.message : 'Bilgiler çıkarılamadı.');
    } finally {
      setYukleniyor(false);
    }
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
          {isDemoData ? 'Demo analiz · Canlı AI kullanılmaz. ' : ''}
          Gerçek sağlık bilgisi, adres veya kimlik bilgisi yazmayın. Yalnızca kurgu bilgiler kullanın;
          bilgiler sayfa yenilenince silinir.
        </AppText>
      </Card>

      <TextField
        label="Hanemi anlatıyorum"
        value={metin}
        onChangeText={setMetin}
        multiline
        placeholder="Kurgu örnek: Tek başıma yaşıyorum. Bir kedim var."
        maxLength={600}
        error={hata}
      />

      <Button
        title="Bilgileri çıkar ve kontrol et"
        arrow
        loading={yukleniyor}
        disabled={metin.trim().length < 5}
        onPress={cikar}
      />
      <Button title="Şimdilik atla, daha sonra tamamla" variant="link" onPress={atla} style={{ marginTop: spacing.md }} />
    </Screen>
  );
}
