import { Ionicons } from '@expo/vector-icons';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';
import { formatDistanceLabel } from '../../services/location/gpsService';
import { NewsItemSummary } from '../../types/news';
import { VerificationStatusPill } from './VerificationStatusPill';

interface NewsFeedCardProps {
  item: NewsItemSummary;
  onOpenDetail: () => void;
  onVerifyPress: () => void;
}

export function NewsFeedCard({
  item,
  onOpenDetail,
  onVerifyPress,
}: NewsFeedCardProps) {
  const distanceLabel = formatDistanceLabel(item.distance_meters);

  return (
    <Pressable onPress={onOpenDetail} style={styles.card}>
      <View style={styles.topRow}>
        <View style={styles.tagRow}>
          {item.is_breaking ? (
            <View style={styles.breakingTag}>
              <Text style={styles.breakingText}>BREAKING</Text>
            </View>
          ) : null}
          <View style={styles.catTag}>
            <Text style={styles.catText}>{item.category.replace('_', ' ')}</Text>
          </View>
        </View>
        <VerificationStatusPill status={item.official_verification_status} />
      </View>

      <Text style={styles.title}>{item.title}</Text>
      <Text style={styles.summary} numberOfLines={3}>
        {item.summary}
      </Text>

      <View style={styles.locationRow}>
        <Ionicons name="location-outline" size={16} color={COLORS.pinterestRed} />
        <Text style={styles.locationText}>{item.event_location_label}</Text>
        {distanceLabel ? (
          <View style={styles.distanceBadge}>
            <Text style={styles.distanceText}>{distanceLabel}</Text>
          </View>
        ) : null}
      </View>

      {item.ai_summary ? (
        <View style={styles.aiBox}>
          <Ionicons name="sparkles-outline" size={14} color={COLORS.pinterestRed} />
          <Text style={styles.aiText} numberOfLines={2}>
            AI Insight ({item.ai_verdict.replace('_', ' ')}): {item.ai_summary}
          </Text>
        </View>
      ) : null}

      <View style={styles.statsRow}>
        <Text style={styles.statText}>
          Eligible: {item.verification_summary.total_eligible_participants}
        </Text>
        <Text style={styles.statText}>
          Support: {item.verification_summary.supporting_responses}
        </Text>
        <Text style={styles.statText}>
          Dispute: {item.verification_summary.contradicting_responses}
        </Text>
      </View>

      <View style={styles.actionsRow}>
        <Pressable onPress={onVerifyPress} style={styles.verifyBtn}>
          <Ionicons name="checkmark-circle-outline" size={16} color={COLORS.white} />
          <Text style={styles.verifyBtnText}>Verify This News</Text>
        </Pressable>

        <Pressable onPress={onOpenDetail} style={styles.detailBtn}>
          <Text style={styles.detailBtnText}>Details</Text>
          <Ionicons name="arrow-forward" size={15} color={COLORS.ink} />
        </Pressable>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: COLORS.white,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.ink,
    padding: SPACING.md,
    gap: SPACING.sm,
  },
  topRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
  },
  tagRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    flexShrink: 1,
  },
  breakingTag: {
    backgroundColor: COLORS.pinterestRed,
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: RADII.pill,
  },
  breakingText: {
    fontFamily: FONTS.headingOswald,
    fontSize: 10.5,
    color: COLORS.white,
  },
  catTag: {
    backgroundColor: COLORS.pinterestBlush,
    borderWidth: 1,
    borderColor: COLORS.pinterestRed,
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: RADII.pill,
  },
  catText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 10.5,
    color: COLORS.pinterestRedDark,
  },
  title: {
    fontFamily: FONTS.headingOswald,
    fontSize: 17,
    lineHeight: 23,
    color: COLORS.ink,
  },
  summary: {
    fontFamily: FONTS.body,
    fontSize: 13.5,
    lineHeight: 20,
    color: COLORS.inkMuted,
  },
  locationRow: {
    flexDirection: 'row',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: 6,
  },
  locationText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13,
    color: COLORS.ink,
  },
  distanceBadge: {
    backgroundColor: COLORS.pinterestTint,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: RADII.pill,
  },
  distanceText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 11.5,
    color: COLORS.pinterestRedDark,
  },
  aiBox: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 6,
    backgroundColor: COLORS.pinterestBlush,
    borderRadius: RADII.sm,
    padding: 8,
    borderWidth: 1,
    borderColor: COLORS.lineSoft,
  },
  aiText: {
    flex: 1,
    fontFamily: FONTS.body,
    fontSize: 12,
    lineHeight: 17,
    color: COLORS.ink,
  },
  statsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    borderTopWidth: 1,
    borderTopColor: COLORS.lineSoft,
    paddingTop: 8,
  },
  statText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12,
    color: COLORS.inkMuted,
  },
  actionsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: SPACING.sm,
  },
  verifyBtn: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    backgroundColor: COLORS.pinterestRed,
    paddingVertical: 10,
    borderRadius: RADII.pill,
  },
  verifyBtnText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13.5,
    color: COLORS.white,
  },
  detailBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: RADII.pill,
    borderWidth: 1.5,
    borderColor: COLORS.ink,
    backgroundColor: COLORS.white,
  },
  detailBtnText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13,
    color: COLORS.ink,
  },
});
