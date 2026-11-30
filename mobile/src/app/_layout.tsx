import { Stack } from 'expo-router';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import {
  DMSans_400Regular,
  DMSans_500Medium,
  DMSans_600SemiBold,
  DMSans_700Bold,
  useFonts,
} from '@expo-google-fonts/dm-sans';
import { AppStateProvider } from '@/state/AppState';
import { colors } from '@/theme';

/**
 * Gezinme yapısı:
 *   /                → index.tsx: duruma göre yönlendirir
 *   /hosgeldin       → karşılama
 *   /giris?mod=...   → kayıt ol / giriş yap
 *   /kurulum/*       → ilk kurulum (1 konum · 2 hane · 3 özet)
 *   /(tabs)/*        → Ana Sayfa · Hazırlık · Harita · AI Asistan · Profil
 */
export default function RootLayout() {
  const [fontsLoaded] = useFonts({
    DMSans_400Regular,
    DMSans_500Medium,
    DMSans_600SemiBold,
    DMSans_700Bold,
  });

  if (!fontsLoaded) return null;

  return (
    <SafeAreaProvider>
      <AppStateProvider>
        <Stack
          screenOptions={{
            headerShown: false,
            contentStyle: { backgroundColor: colors.background },
            animation: 'slide_from_right',
          }}
        >
          <Stack.Screen name="index" options={{ animation: 'none' }} />
          <Stack.Screen name="hosgeldin" options={{ animation: 'fade' }} />
          <Stack.Screen name="(tabs)" options={{ animation: 'fade', gestureEnabled: false }} />
        </Stack>
      </AppStateProvider>
    </SafeAreaProvider>
  );
}
