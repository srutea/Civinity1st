import { Ionicons } from '@expo/vector-icons';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';
import { IdentityType } from '../../types/auth';

interface IdentityTypeSelectorProps {
  value: IdentityType;
  onChange: (type: IdentityType) => void;
  error?: string;
}

const OPTIONS: { value: IdentityType; label: string; shortLabel: string; icon: 'card' | 'document-text' }[] = [
  {
    value: 'NID',
    label: 'National ID (NID)',
    shortLabel: 'National ID (NID)',
    icon: 'card',
  },
  {
    value: 'BIRTH_CERTIFICATE',
    label: 'Birth Certificate',
    shortLabel: 'Birth Certificate',
    icon: 'document-text',
  },
];

export function IdentityTypeSelector({
  value,
  onChange,
  error,
}: IdentityTypeSelectorProps) {
  return (
    <View style={styles.wrapper}>
      <Text style={styles.label}>
        Identity Document Type <Text style={styles.requiredMark}>*</Text>
      </Text>

      <View style={styles.row} accessibilityRole="radiogroup">
        {OPTIONS.map((option) => {
          const selected = value === option.value;
          return (
            <Pressable
              key={option.value}
              onPress={() => onChange(option.value)}
              accessibilityRole="radio"
              accessibilityState={{ selected }}
              style={[styles.option, selected ? styles.optionSelected : styles.optionIdle]}
            >
              <View style={styles.radioRow}>
                <View style={[styles.radioOuter, selected && styles.radioOuterActive]}>
                  {selected ? <View style={styles.radioInner} /> : null}
                </View>
                <Ionicons
                  name={option.icon}
                  size={18}
                  color={COLORS.chocopie}
                />
              </View>
              <Text style={styles.optionText}>{option.shortLabel}</Text>
            </Pressable>
          );
        })}
      </View>

      {error ? <Text style={styles.errorText}>{error}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    gap: 6,
  },
  label: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 14,
    color: COLORS.chocopie,
  },
  requiredMark: {
    color: COLORS.statusNotVerifiedBg,
  },
  row: {
    flexDirection: 'row',
    gap: SPACING.sm,
  },
  option: {
    flex: 1,
    borderRadius: RADII.md,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    padding: SPACING.sm,
    gap: 6,
  },
  optionSelected: {
    backgroundColor: COLORS.pinterestTint,
    borderColor: COLORS.pinterestRed,
  },
  optionIdle: {
    backgroundColor: COLORS.surface,
  },
  radioRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  radioOuter: {
    width: 18,
    height: 18,
    borderRadius: 9,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: COLORS.surface,
  },
  radioOuterActive: {
    borderColor: COLORS.pinterestRed,
    backgroundColor: COLORS.white,
  },
  radioInner: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: COLORS.pinterestRed,
  },
  optionText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13,
    color: COLORS.chocopie,
  },
  errorText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12,
    color: COLORS.statusNotVerifiedBg,
  },
});
