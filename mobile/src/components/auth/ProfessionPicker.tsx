import { Ionicons } from '@expo/vector-icons';
import { useState } from 'react';
import {
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';
import { PROFESSION_OPTIONS, Profession } from '../../types/auth';

interface ProfessionPickerProps {
  value: Profession;
  onChange: (profession: Profession) => void;
  error?: string;
}

export function ProfessionPicker({ value, onChange, error }: ProfessionPickerProps) {
  const [open, setOpen] = useState(false);

  return (
    <View style={styles.wrapper}>
      <Text style={styles.label}>
        Profession <Text style={styles.requiredMark}>*</Text>
      </Text>

      <Pressable
        onPress={() => setOpen(true)}
        accessibilityRole="button"
        accessibilityLabel="Select Profession"
        style={[styles.trigger, error ? styles.triggerError : null]}
      >
        <View style={styles.triggerLeft}>
          <Ionicons name="briefcase-outline" size={20} color={COLORS.chocopie} />
          <Text style={styles.triggerText}>{value}</Text>
        </View>
        <Ionicons name="chevron-down" size={20} color={COLORS.chocopie} />
      </Pressable>

      {error ? <Text style={styles.errorText}>{error}</Text> : null}

      <Modal
        visible={open}
        transparent
        animationType="fade"
        onRequestClose={() => setOpen(false)}
      >
        <Pressable style={styles.backdrop} onPress={() => setOpen(false)}>
          <View style={styles.sheet}>
            <View style={styles.sheetHeader}>
              <Text style={styles.sheetTitle}>Select Profession</Text>
              <Pressable onPress={() => setOpen(false)} hitSlop={10}>
                <Ionicons name="close" size={22} color={COLORS.chocopie} />
              </Pressable>
            </View>
            <ScrollView>
              {PROFESSION_OPTIONS.map((option) => {
                const selected = option === value;
                return (
                  <Pressable
                    key={option}
                    onPress={() => {
                      onChange(option);
                      setOpen(false);
                    }}
                    style={[styles.optionRow, selected && styles.optionRowSelected]}
                  >
                    <Text style={styles.optionText}>{option}</Text>
                    {selected ? (
                      <Ionicons name="checkmark-circle" size={20} color={COLORS.chocopie} />
                    ) : null}
                  </Pressable>
                );
              })}
            </ScrollView>
          </View>
        </Pressable>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    gap: 5,
  },
  label: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 14,
    color: COLORS.chocopie,
  },
  requiredMark: {
    color: COLORS.statusNotVerifiedBg,
  },
  trigger: {
    minHeight: 50,
    backgroundColor: COLORS.surface,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    borderRadius: RADII.md,
    paddingHorizontal: SPACING.sm + 2,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  triggerError: {
    borderColor: COLORS.statusNotVerifiedBg,
  },
  triggerLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: SPACING.xs,
  },
  triggerText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 15,
    color: COLORS.chocopie,
  },
  errorText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12,
    color: COLORS.statusNotVerifiedBg,
  },
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(67, 47, 46, 0.45)',
    justifyContent: 'center',
    padding: SPACING.lg,
  },
  sheet: {
    backgroundColor: COLORS.surface,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    overflow: 'hidden',
    maxHeight: '70%',
  },
  sheetHeader: {
    backgroundColor: COLORS.lavender,
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.sm + 2,
    borderBottomWidth: 2,
    borderBottomColor: COLORS.chocopie,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  sheetTitle: {
    fontFamily: FONTS.headingOswald,
    fontSize: 17,
    color: COLORS.chocopie,
  },
  optionRow: {
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.sm + 4,
    borderBottomWidth: 1,
    borderBottomColor: '#ece4df',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  optionRowSelected: {
    backgroundColor: COLORS.butter,
  },
  optionText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 15,
    color: COLORS.chocopie,
  },
});
