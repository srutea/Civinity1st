import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';

interface LoadingIndicatorProps {
  message?: string;
}

export function LoadingIndicator({ message = 'Please wait...' }: LoadingIndicatorProps) {
  return (
    <View style={styles.container} accessibilityRole="progressbar">
      <ActivityIndicator size="small" color={COLORS.chocopie} />
      <Text style={styles.text}>{message}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: SPACING.sm,
    backgroundColor: COLORS.lavenderSoft,
    borderRadius: RADII.md,
    borderWidth: 1.5,
    borderColor: COLORS.chocopie,
    paddingVertical: SPACING.sm,
    paddingHorizontal: SPACING.md,
  },
  text: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 14,
    color: COLORS.chocopie,
  },
});
