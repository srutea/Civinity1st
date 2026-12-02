import { Ionicons } from '@expo/vector-icons';
import { StyleSheet, Text, View } from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';

interface ErrorMessageProps {
  message?: string | null;
}

export function ErrorMessage({ message }: ErrorMessageProps) {
  if (!message) {
    return null;
  }

  return (
    <View style={styles.container} accessibilityRole="alert">
      <Ionicons name="alert-circle" size={18} color={COLORS.statusNotVerifiedText} />
      <Text style={styles.text}>{message}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: SPACING.xs,
    backgroundColor: COLORS.statusNotVerifiedBg,
    borderRadius: RADII.sm,
    borderWidth: 1.5,
    borderColor: COLORS.chocopie,
    paddingHorizontal: SPACING.sm,
    paddingVertical: SPACING.xs + 2,
  },
  text: {
    flex: 1,
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13,
    lineHeight: 19,
    color: COLORS.statusNotVerifiedText,
  },
});
