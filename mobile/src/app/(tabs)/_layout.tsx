import type { ComponentProps } from 'react';
import { StyleSheet, View, type ColorValue } from 'react-native';
import { Redirect } from 'expo-router';
import { Tabs } from 'expo-router/tabs';
import { Feather, Ionicons } from '@expo/vector-icons';
import { useApp } from '@/state/AppState';
import { colors, fonts } from '@/theme';

type TabIconProps = { focused: boolean; color: ColorValue };

function featherIcon(name: ComponentProps<typeof Feather>['name']) {
  return ({ focused, color }: TabIconProps) => (
    <View style={[styles.pill, focused && styles.pillActive]}>
      <Feather name={name} size={24} color={color as string} />
    </View>
  );
}

function sparkleIcon({ focused, color }: TabIconProps) {
  return (
    <View style={[styles.pill, focused && styles.pillActive]}>
      <Ionicons name={focused ? 'sparkles' : 'sparkles-outline'} size={24} color={color as string} />
    </View>
  );
}

export default function TabsLayout() {
  const { kullanici, kurulumTamam } = useApp();
  if (!kullanici) return <Redirect href="/hosgeldin" />;
  if (!kurulumTamam) return <Redirect href="/kurulum/konum" />;

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.primary,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarStyle: styles.bar,
        tabBarLabelStyle: styles.label,
        tabBarItemStyle: { paddingTop: 4 },
      }}
    >
      <Tabs.Screen name="ana-sayfa" options={{ title: 'Ana Sayfa', tabBarIcon: featherIcon('home') }} />
      <Tabs.Screen name="hazirlik" options={{ title: 'Hazırlık', tabBarIcon: featherIcon('shield') }} />
      <Tabs.Screen name="harita" options={{ title: 'Harita', tabBarIcon: featherIcon('map') }} />
      <Tabs.Screen name="asistan" options={{ title: 'AI Asistan', tabBarIcon: sparkleIcon }} />
      <Tabs.Screen name="profil" options={{ title: 'Profil', tabBarIcon: featherIcon('user') }} />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  bar: {
    backgroundColor: colors.surface,
    borderTopColor: colors.border,
  },
  label: { fontFamily: fonts.medium, fontSize: 13, marginTop: 6 },
  pill: { width: 64, height: 36, borderRadius: 18, alignItems: 'center', justifyContent: 'center' },
  pillActive: { backgroundColor: colors.primarySoft },
});
