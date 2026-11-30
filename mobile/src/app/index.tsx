import { Redirect } from 'expo-router';
import { useApp } from '@/state/AppState';

/** Başlangıç yönlendirmesi: oturum yok → karşılama; kurulum bitmedi → kurulum; aksi → ana sayfa. */
export default function Index() {
  const { kullanici, mahalle, kurulumTamam } = useApp();
  if (!kullanici) return <Redirect href="/hosgeldin" />;
  if (!kurulumTamam) return <Redirect href={mahalle ? '/kurulum/hane' : '/kurulum/konum'} />;
  return <Redirect href="/ana-sayfa" />;
}
