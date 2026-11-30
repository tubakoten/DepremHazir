import { Redirect, Stack } from 'expo-router';
import { useApp } from '@/state/AppState';
import { colors } from '@/theme';

export default function KurulumLayout() {
  const { kullanici } = useApp();
  if (!kullanici) return <Redirect href="/hosgeldin" />;
  return (
    <Stack
      screenOptions={{
        headerShown: false,
        contentStyle: { backgroundColor: colors.background },
        animation: 'slide_from_right',
      }}
    />
  );
}
