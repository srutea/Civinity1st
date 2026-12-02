import { Ionicons } from '@expo/vector-icons';
import { useState } from 'react';
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';
import { PrimaryButton } from '../common/PrimaryButton';

interface TermsCheckboxProps {
  checked: boolean;
  onToggle: (next: boolean) => void;
  error?: string;
}

export function TermsCheckbox({ checked, onToggle, error }: TermsCheckboxProps) {
  const [policyOpen, setPolicyOpen] = useState(false);

  return (
    <View style={styles.wrapper}>
      <View style={styles.row}>
        <Pressable
          onPress={() => onToggle(!checked)}
          accessibilityRole="checkbox"
          accessibilityState={{ checked }}
          accessibilityLabel="Accept Terms and Conditions"
          style={[styles.checkbox, checked && styles.checkboxChecked]}
        >
          {checked ? (
            <Ionicons name="checkmark" size={16} color={COLORS.white} />
          ) : null}
        </Pressable>

        <View style={styles.textWrap}>
          <Text style={styles.label}>
            I agree to the Civinity Terms & Conditions and{' '}
            <Text
              onPress={() => setPolicyOpen(true)}
              style={styles.linkText}
              accessibilityRole="link"
            >
              Privacy Policy
            </Text>
            .
          </Text>
        </View>
      </View>

      {error ? <Text style={styles.errorText}>{error}</Text> : null}

      <Modal
        visible={policyOpen}
        transparent
        animationType="slide"
        onRequestClose={() => setPolicyOpen(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={styles.modalCard}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Civinity Privacy Policy</Text>
              <Pressable onPress={() => setPolicyOpen(false)} hitSlop={10}>
                <Ionicons name="close" size={22} color={COLORS.chocopie} />
              </Pressable>
            </View>
            <ScrollView contentContainerStyle={styles.modalBody}>
              <Text style={styles.policyText}>
                1. Identity Protection: Your National ID (NID) or Birth Certificate number is
                used solely to prevent duplicate or fraudulent reporting and verify citizen
                eligibility. Full identity numbers are never shown publicly.
              </Text>
              <Text style={styles.policyText}>
                2. Phone OTP Security: Your Bangladesh phone number is used for one-time
                verification codes and account security notices. Masked digits are shown on
                login screens.
              </Text>
              <Text style={styles.policyText}>
                3. Location-Based Reporting: Live or selected area coordinates are used to
                surface verified local news and community issues in Bangladesh.
              </Text>
            </ScrollView>
            <View style={styles.modalFooter}>
              <PrimaryButton label="Close" onPress={() => setPolicyOpen(false)} />
            </View>
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    gap: 5,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: SPACING.sm,
  },
  checkbox: {
    width: 24,
    height: 24,
    borderRadius: 7,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    backgroundColor: COLORS.surface,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 2,
  },
  checkboxChecked: {
    backgroundColor: COLORS.pinterestRed,
    borderColor: COLORS.pinterestRed,
  },
  textWrap: {
    flex: 1,
  },
  label: {
    fontFamily: FONTS.body,
    fontSize: 13.5,
    lineHeight: 20,
    color: COLORS.chocopie,
  },
  linkText: {
    fontFamily: FONTS.bodySemiBold,
    textDecorationLine: 'underline',
    color: COLORS.chocopie,
  },
  errorText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12,
    color: COLORS.statusNotVerifiedBg,
  },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(67, 47, 46, 0.5)',
    justifyContent: 'center',
    padding: SPACING.md,
  },
  modalCard: {
    backgroundColor: COLORS.surface,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    overflow: 'hidden',
    maxHeight: '80%',
  },
  modalHeader: {
    backgroundColor: COLORS.butter,
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.sm + 2,
    borderBottomWidth: 2,
    borderBottomColor: COLORS.chocopie,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  modalTitle: {
    fontFamily: FONTS.headingOswald,
    fontSize: 18,
    color: COLORS.chocopie,
  },
  modalBody: {
    padding: SPACING.md,
    gap: SPACING.sm,
  },
  policyText: {
    fontFamily: FONTS.body,
    fontSize: 14,
    lineHeight: 21,
    color: COLORS.chocopie,
  },
  modalFooter: {
    padding: SPACING.md,
    borderTopWidth: 1,
    borderTopColor: '#ece4df',
  },
});
