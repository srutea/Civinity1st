import { StyleSheet, Text, View } from 'react-native';

import { COLORS, FONTS, RADII } from '../../constants/theme';
import { OfficialVerificationStatus } from '../../types/news';

interface VerificationStatusPillProps {
  status: OfficialVerificationStatus;
}

const STATUS_META: Record<
  OfficialVerificationStatus,
  { label: string; bg: string; text: string }
> = {
  VERIFIED: {
    label: 'VERIFIED',
    bg: COLORS.statusVerifiedBg,
    text: COLORS.statusVerifiedText,
  },
  NOT_VERIFIED: {
    label: 'NOT VERIFIED',
    bg: COLORS.statusNotVerifiedBg,
    text: COLORS.statusNotVerifiedText,
  },
  PENDING_REVIEW: {
    label: 'UNDER REVIEW',
    bg: COLORS.pinterestTint,
    text: COLORS.pinterestRedDark,
  },
  NEW: {
    label: 'NEW',
    bg: COLORS.statusNewBg,
    text: COLORS.statusNewText,
  },
};

export function VerificationStatusPill({ status }: VerificationStatusPillProps) {
  const meta = STATUS_META[status] ?? STATUS_META.NEW;
  return (
    <View style={[styles.pill, { backgroundColor: meta.bg }]}>
      <Text style={[styles.text, { color: meta.text }]}>{meta.label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  pill: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: RADII.pill,
    borderWidth: 1.5,
    borderColor: COLORS.ink,
  },
  text: {
    fontFamily: FONTS.headingOswald,
    fontSize: 11,
    letterSpacing: 0.5,
  },
});
