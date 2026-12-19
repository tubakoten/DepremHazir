import { useRef, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  Linking,
  FlatList,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  TextInput,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Feather } from '@expo/vector-icons';
import { router } from 'expo-router';
import { AppText, Badge, Card } from '@/components';
import { asistanRepo, isAsistanDemo } from '@/data/repositories';
import { asistanEylemi, onerilenSorular } from '@/data/asistanOneriler';
import { gorunenKaynaklar } from '@/data/asistanKaynaklari';
import type { AsistanCevap } from '@/data/types';
import { useApp } from '@/state/AppState';
import { colors, fonts, radius, spacing } from '@/theme';

type Mesaj = {
  id: string;
  rol: 'kullanici' | 'asistan';
  metin: string;
  kaynaklar?: AsistanCevap['kaynaklar'];
  /** Asistan cevabının yanıtladığı soru ("uygulamada aç" düğmesi için). */
  soru?: string;
  hata?: boolean;
};

/**
 * AI Asistan sekmesi. Mock: anahtar kelimeyle hazır AFAD cevapları.
 * API: /asistan/sor → Gemini + AFAD belgeleriyle RAG, kaynak gösteren cevap.
 */
export default function Asistan() {
  const { household } = useApp();
  const [mesajlar, setMesajlar] = useState<Mesaj[]>([]);
  const [girdi, setGirdi] = useState('');
  const [bekliyor, setBekliyor] = useState(false);
  const gonderiliyor = useRef(false);
  const listRef = useRef<FlatList<Mesaj>>(null);

  const sor = async (soru: string) => {
    const q = soru.trim();
    // Aynı render içinde klavye ve düğme art arda tetiklenebilir.
    if (!q || gonderiliyor.current) return;
    gonderiliyor.current = true;
    setGirdi('');
    setMesajlar((m) => [...m, { id: `${Date.now()}-k`, rol: 'kullanici', metin: q }]);
    setBekliyor(true);
    try {
      const c = await asistanRepo.sor(q, household);
      setMesajlar((m) => [...m, { id: `${Date.now()}-a`, rol: 'asistan', metin: c.cevap, kaynaklar: c.kaynaklar, soru: q }]);
    } catch (e) {
      setGirdi((draft) => draft || q);
      setMesajlar((m) => [
        ...m,
        { id: `${Date.now()}-h`, rol: 'asistan', metin: e instanceof Error ? e.message : 'Cevap alınamadı.', hata: true },
      ]);
    } finally {
      gonderiliyor.current = false;
      setBekliyor(false);
      setTimeout(() => listRef.current?.scrollToEnd({ animated: true }), 50);
    }
  };

  // Hazır sorular giriş kutusunun hemen üstünde, yatay kaydırılır: başparmağa
  // yakın, her zaman ulaşılabilir ve sohbet alanını kaplamaz. Sorulanlar çıkar.
  const oneriler = onerilenSorular(
    household,
    mesajlar.filter((m) => m.rol === 'kullanici').map((m) => m.metin),
  );

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <KeyboardAvoidingView
        style={{ flex: 1 }}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        keyboardVerticalOffset={Platform.OS === 'ios' ? 90 : 0}
      >
        <View style={styles.header}>
          <AppText variant="h2">Hazırlık asistanı</AppText>
          {isAsistanDemo && <Badge label="Demo · Canlı AI yok" />}
        </View>

        <FlatList
          ref={listRef}
          data={mesajlar}
          keyExtractor={(m) => m.id}
          style={{ flex: 1 }}
          contentContainerStyle={styles.list}
          ListHeaderComponent={
            <Card tone="mint" style={{ marginBottom: spacing.lg }}>
              <AppText variant="body">
                Deprem hazırlığıyla ilgili sorularınızı sorun. Cevaplar AFAD kaynaklarına dayanır ve
                kaynağı gösterilir. Acil durumda <AppText variant="bodyMedium">112</AppText>’yi arayın.
              </AppText>
            </Card>
          }
          ListFooterComponent={
            bekliyor ? <ActivityIndicator color={colors.primary} style={{ marginVertical: spacing.md }} /> : undefined
          }
          renderItem={({ item }) => {
            const eylem = item.rol === 'asistan' && !item.hata && item.soru ? asistanEylemi(item.soru) : null;
            return (
            <View style={[styles.bubble, item.rol === 'kullanici' ? styles.user : styles.bot]}>
              <AppText variant="body" color={item.rol === 'kullanici' ? colors.textOnDark : colors.text}>
                {item.metin}
              </AppText>
              {!!item.kaynaklar?.length && (
                <View style={styles.sources}>
                  <Feather name="book-open" size={14} color={colors.primary} />
                  <View style={{ marginLeft: 6, flex: 1 }}>
                    {gorunenKaynaklar(item.kaynaklar).map((k, i) => {
                      const url = k.url;
                      const ac = url && /^https:\/\/([a-z0-9-]+\.)*afad\.gov\.tr\//i.test(url)
                        ? () => Linking.openURL(url).catch(() => Alert.alert('Kaynak açılamadı.'))
                        : undefined;
                      return (
                        <AppText key={k.id ?? i} variant="caption" color={colors.primary}
                          accessibilityRole={ac ? 'link' : undefined} onPress={ac}>
                          Kaynak: {k.kurum} — {k.baslik}{k.sayfa ? ', s. ' + k.sayfa : ''}
                        </AppText>
                      );
                    })}
                  </View>
                </View>
              )}
              {eylem && (
                <Pressable
                  onPress={() => router.navigate(eylem.hedef)}
                  style={styles.action}
                  accessibilityRole="button"
                >
                  <Feather name={eylem.hedef === '/harita' ? 'map' : 'check-square'} size={16} color={colors.primary} />
                  <AppText variant="bodySm" color={colors.primary} style={{ flex: 1 }}>
                    {eylem.etiket}
                  </AppText>
                  <Feather name="chevron-right" size={16} color={colors.primary} />
                </Pressable>
              )}
            </View>
            );
          }}
        />

        {oneriler.length > 0 && !bekliyor && (
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            keyboardShouldPersistTaps="handled"
            contentContainerStyle={styles.chips}
            style={styles.chipsBar}
          >
            {oneriler.map((s) => (
              <Pressable key={s} onPress={() => sor(s)} style={styles.chip}>
                <AppText variant="bodySm" color={colors.primaryOnSoft}>
                  {s}
                </AppText>
              </Pressable>
            ))}
          </ScrollView>
        )}

        <View style={styles.inputRow}>
          <TextInput
            value={girdi}
            onChangeText={setGirdi}
            maxLength={500}
            placeholder="Bir soru yazın…"
            placeholderTextColor={colors.textSubtle}
            style={styles.input}
            onSubmitEditing={() => sor(girdi)}
            returnKeyType="send"
          />
          <Pressable
            onPress={() => sor(girdi)}
            disabled={!girdi.trim() || bekliyor}
            style={[styles.send, (!girdi.trim() || bekliyor) && { backgroundColor: colors.disabled }]}
            accessibilityLabel="Gönder"
          >
            <Feather name="arrow-up" size={22} color={colors.textOnDark} />
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: spacing.screen,
    paddingVertical: spacing.md,
  },
  list: { paddingHorizontal: spacing.screen, paddingBottom: spacing.lg },
  bubble: { maxWidth: '88%', borderRadius: radius.lg, padding: spacing.md, marginBottom: spacing.sm },
  user: { alignSelf: 'flex-end', backgroundColor: colors.primary, borderBottomRightRadius: 6 },
  bot: {
    alignSelf: 'flex-start',
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderBottomLeftRadius: 6,
  },
  sources: { flexDirection: 'row', alignItems: 'center', marginTop: spacing.sm },
  action: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginTop: spacing.sm,
    paddingVertical: 10,
    paddingHorizontal: 12,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.primary,
  },
  // Sohbet uzayınca liste bu satırı ezmesin (yazılar alttan kesiliyordu).
  chipsBar: { flexGrow: 0, flexShrink: 0, backgroundColor: colors.background },
  chips: { gap: spacing.xs, paddingHorizontal: spacing.screen, paddingVertical: spacing.sm, alignItems: 'center' },
  chip: {
    backgroundColor: colors.primarySoft,
    borderRadius: radius.pill,
    paddingHorizontal: 14,
    paddingVertical: 10,
  },
  inputRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    paddingHorizontal: spacing.screen,
    paddingVertical: spacing.sm,
    backgroundColor: colors.background,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: colors.border,
  },
  input: {
    flex: 1,
    height: 50,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.borderStrong,
    backgroundColor: colors.surface,
    paddingHorizontal: spacing.md,
    fontFamily: fonts.regular,
    fontSize: 16,
    color: colors.text,
  },
  send: {
    width: 50,
    height: 50,
    borderRadius: radius.md,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
