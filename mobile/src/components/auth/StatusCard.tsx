import { Ionicons } from '@expo/vector-icons';
import { StyleSheet, Text, View } from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';
import { IdentityVerificationStatus } from '../../types/auth';

interface StatusCardProps {
  status: IdentityVerificationStatus;
  phoneVerifiedNote?: boolean;
  subtitle?: string;
}

const STATUS_CONFIG: Record<
  IdentityVerificationStatus,
  {
    badgeLabel: string;
    title: string;
    description: string;
    bgColor: string;
    badgeBg: string;
    badgeText: string;
    icon: 'time' | 'checkmark-circle' | 'close-circle';
    iconColor: string;
  }
> = {
  PENDING: {
    badgeLabel: 'PENDING IDENTITY REVIEW',
    title: 'Identity Review In Progress',
    description: 'Your identity information is awaiting verification.',
    bgColor: COLORS.butter,
    badgeBg: COLORS.lavender,
    badgeText: COLORS.chocopie,
    icon: 'time',
    iconColor: COLORS.chocopie,
  },
  VERIFIED: {
    badgeLabel: 'VERIFIED CITIZEN',
    title: 'Identity Approved',
    description: 'Your citizen account has been verified.',
    bgColor: COLORS.surface,
    badgeBg: COLORS.statusVerifiedBg,
    badgeText: COLORS.statusVerifiedText,
    icon: 'checkmark-circle',
    iconColor: COLORS.chocopie,
  },
  REJECTED: {
    badgeLabel: 'NOT VERIFIED',
    title: 'Verification Unsuccessful',
    description: 'Your identity verification could not be completed.',
    bgColor: '#fff6f6',
    badgeBg: COLORS.statusNotVerifiedBg,
    badgeText: COLORS.statusNotVerifiedText,
    icon: 'close-circle',
    iconColor: COLORS.statusNotVerifiedBg,
  },
};

export function StatusCard({
  status,
  phoneVerifiedNote = false,
  subtitle,
}: StatusCardProps) {
  const cfg = STATUS_CONFIG[status];

  return (
    <View style={[styles.card, { backgroundColor: cfg.bgColor }]}>
      <View style={styles.topRow}>
        <View style={[styles.badge, { backgroundColor: cfg.badgeBg }]}>
          <Text style={[styles.badgeText, { color: cfg.badgeText }]}>
            {cfg.badgeLabel}
          </Text>
        </View>
        <Ionicons name={cfg.icon} size={30} color={cfg.iconColor} />
      </View>

      <Text style={styles.title}>{cfg.title}</Text>
      <Text style={styles.description}>{cfg.description}</Text>

      {phoneVerifiedNote && status !== 'VERIFIED' ? (
        <View style={styles.noteBox}>
          <Ionicons name="call-outline" size={16} color={COLORS.chocopie} />
          <Text style={styles.noteText}>
            Phone OTP confirmed. Government identity verification is checked separately.
          </Text>
        </View>
      ) : null}

      {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    padding: SPACING.lg,
    gap: SPACING.sm,
  },
  topRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: SPACING.sm,
  },
  badge: {
    paddingHorizontal: 12,
    paddingVertical: 5,
    borderRadius: RADII.pill,
    borderWidth: 1.5,
    borderColor: COLORS.chocopie,
  },
  badgeText: {
    fontFamily: FONTS.headingOswald,
    fontSize: 12,
    letterSpacing: 0.6,
  },
  title: {
    fontFamily: FONTS.headingOswald,
    fontSize: 22,
    color: COLORS.chocopie,
  },
  description: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 16,
    lineHeight: 23,
    color: COLORS.chocopie,
  },
  noteBox: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 8,
    backgroundColor: COLORS.lavenderSoft,
    borderRadius: RADII.sm,
    borderWidth: 1.5,
    borderColor: COLORS.chocopie,
    padding: SPACING.sm,
    marginTop: 4,
  },
  noteText: {
    flex: 1,
    fontFamily: FONTS.body,
    fontSize: 13,
    color: COLORS.chocopie,
  },
  subtitle: {
    fontFamily: FONTS.body,
    fontSize: 13,
    color: COLORS.textSecondary,
  },
});
