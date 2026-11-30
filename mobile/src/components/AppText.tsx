import { Text, type TextProps } from 'react-native';
import { colors, typography, type TypographyVariant } from '@/theme';

type Props = TextProps & {
  variant?: TypographyVariant;
  color?: string;
  align?: 'left' | 'center' | 'right';
};

/** Tüm metinler bunu kullanır → font ve boyutlar tek yerden yönetilir. */
export function AppText({ variant = 'body', color = colors.text, align, style, ...rest }: Props) {
  return (
    <Text
      {...rest}
      style={[typography[variant], { color }, align ? { textAlign: align } : null, style]}
    />
  );
}
