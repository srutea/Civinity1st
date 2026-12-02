import { ActivityIndicator, Pressable, StyleSheet, Text, ViewStyle } from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';

type ButtonVariant = 'primary' | 'secondary' | 'lavender' | 'outline';

interface PrimaryButtonProps {
  label: string;
  onPress: () => void;
  loading?: boolean;
  disabled?: boolean;
  variant?: ButtonVariant;
  style?: ViewStyle;
}

export function PrimaryButton({
  label,
  onPress,
  loading = false,
  disabled = false,
  variant = 'primary',
  style,
}: PrimaryButtonProps) {
  const isDisabled = disabled || loading;

  const variantContainer =
    variant === 'primary'
      ? styles.primaryBg
      : variant === 'secondary'
      ? styles.secondaryBg
      : variant === 'lavender'
      ? styles.lavenderBg
      : styles.outlineBg;

  const variantText =
    variant === 'primary' ? styles.primaryText : styles.darkText;

  return (
    <Pressable
      onPress={onPress}
      disabled={isDisabled}
      accessibilityRole="button"
      accessibilityState={{ disabled: isDisabled, busy: loading }}
      style={({ pressed }) => [
        styles.button,
        variantContainer,
        isDisabled && styles.disabled,
        pressed && !isDisabled && styles.pressed,
        style,
      ]}
    >
      {loading ? (
        <ActivityIndicator
          size="small"
          color={variant === 'primary' ? COLORS.white : COLORS.pinterestRed}
        />
      ) : (
        <Text style={[styles.text, variantText]}>{label}</Text>
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: 52,
    borderRadius: RADII.pill,
    borderWidth: 2,
    borderColor: COLORS.pinterestRed,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.sm,
  },
  primaryBg: {
    backgroundColor: COLORS.pinterestRed,
    borderColor: COLORS.pinterestRed,
  },
  secondaryBg: {
    backgroundColor: COLORS.pinterestTint,
    borderColor: COLORS.pinterestRed,
  },
  lavenderBg: {
    backgroundColor: COLORS.pinterestBlush,
    borderColor: COLORS.pinterestRed,
  },
  outlineBg: {
    backgroundColor: COLORS.white,
    borderColor: COLORS.ink,
  },
  text: {
    fontFamily: FONTS.headingOswald,
    fontSize: 16,
    letterSpacing: 0.4,
  },
  primaryText: {
    color: COLORS.white,
  },
  darkText: {
    color: COLORS.pinterestRed,
  },
  disabled: {
    opacity: 0.55,
  },
  pressed: {
    opacity: 0.88,
    transform: [{ scale: 0.99 }],
  },
});
