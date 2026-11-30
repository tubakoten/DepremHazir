/** 4'lük ızgara. Ekran kenar boşluğu: spacing.screen */
export const spacing = {
  xxs: 4,
  xs: 8,
  sm: 12,
  md: 16,
  lg: 20,
  xl: 24,
  xxl: 32,
  screen: 20,
} as const;

export const radius = {
  sm: 10,
  md: 16, // input, buton
  lg: 22, // kart
  xl: 28, // hero kart
  pill: 999,
} as const;

export const shadow = {
  card: {
    shadowColor: '#1F3349',
    shadowOpacity: 0.06,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 4 },
    elevation: 2,
  },
  button: {
    shadowColor: '#3A7F78',
    shadowOpacity: 0.25,
    shadowRadius: 10,
    shadowOffset: { width: 0, height: 4 },
    elevation: 3,
  },
} as const;
