import Svg, { Path, Rect } from 'react-native-svg';
import { colors } from '@/theme';

/** Uygulama simgesi: lacivert kare içinde kalkan + köprü. Figma'daki ikonun sadeleştirilmiş hali. */
export function Logo({ size = 56 }: { size?: number }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 64 64">
      <Rect width="64" height="64" rx="16" fill={colors.navy} />
      <Path
        d="M32 12 L48 18 V31 C48 41 41 48.5 32 52 C23 48.5 16 41 16 31 V18 Z"
        stroke={colors.mint}
        strokeWidth={2.4}
        fill="none"
        strokeLinejoin="round"
      />
      {/* köprü kuleleri ve halat */}
      <Path
        d="M25 23 V39 M39 23 V39 M22 36 H42 M25 25 Q32 33 39 25"
        stroke={colors.mint}
        strokeWidth={2}
        fill="none"
        strokeLinecap="round"
      />
      <Path d="M27 42 L31 45.5 L37 39.5" stroke={colors.mint} strokeWidth={2} fill="none" strokeLinecap="round" />
    </Svg>
  );
}
