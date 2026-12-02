export const COLORS = {
  // Core Civinity Brand Palette (White + Pinterest Red)
  white: '#ffffff',
  pinterestRed: '#e60023',
  pinterestRedDark: '#ad081b',
  pinterestBlush: '#fff5f6',
  pinterestTint: '#ffebee',
  ink: '#111111',
  inkMuted: '#5f5f5f',
  lineSoft: '#e5e5e5',

  // Semantic Aliases (kept compatible across components)
  chocolate: '#111111',
  chocolateSoft: '#fff5f6',
  chocolateTint: '#ffebee',
  skyBlue: '#ffffff',
  butter: '#fff5f6',
  chocopie: '#111111',
  lavender: '#ffebee',
  lavenderSoft: '#fff5f6',

  // Backgrounds & Surfaces
  background: '#ffffff',
  surface: '#ffffff',
  surfaceWarm: '#fff5f6',
  border: '#e60023',

  // Typography
  textPrimary: '#111111',
  textSecondary: '#5f5f5f',
  textInverse: '#ffffff',

  // Verification Status Badges
  statusNewBg: '#ffebee',
  statusNewText: '#ad081b',
  statusVerifiedBg: '#7ed957', // Lime green
  statusVerifiedText: '#111111',
  statusNotVerifiedBg: '#8b1e1e', // Dark red
  statusNotVerifiedText: '#ffffff',
} as const;

export const FONTS = {
  displayCute: 'Inter_700Bold',
  headingOswald: 'Inter_700Bold',
  subheadingOswald: 'Inter_600SemiBold',
  body: 'Inter_400Regular',
  bodyMedium: 'Inter_500Medium',
  bodySemiBold: 'Inter_600SemiBold',
} as const;

export const SPACING = {
  xs: 6,
  sm: 10,
  md: 16,
  lg: 22,
  xl: 30,
} as const;

export const RADII = {
  sm: 10,
  md: 16,
  lg: 22,
  pill: 999,
} as const;
