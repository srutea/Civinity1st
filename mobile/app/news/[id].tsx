import { Ionicons } from '@expo/vector-icons';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { ErrorMessage } from '../../src/components/common/ErrorMessage';
import { LoadingIndicator } from '../../src/components/common/LoadingIndicator';
import { PrimaryButton } from '../../src/components/common/PrimaryButton';
import { VerificationStatusPill } from '../../src/components/news/VerificationStatusPill';
import { LocationVerifyModal } from '../../src/components/verification/LocationVerifyModal';
import { COLORS, FONTS, RADII, SPACING } from '../../src/constants/theme';
import { formatDistanceLabel } from '../../src/services/location/gpsService';
import { newsService } from '../../src/services/news/newsService';
import { useLocationStore } from '../../src/store/locationStore';

export default function NewsDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const newsId = id ?? '';
  const queryClient = useQueryClient();
  const coords = useLocationStore((s) => s.coords);
  const [verifyOpen, setVerifyOpen] = useState(false);

  const { data: news, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['news-detail', newsId, coords?.latitude, coords?.longitude],
    queryFn: () =>
      newsService.fetchNewsDetail(
        newsId,
        coords ? { lat: coords.latitude, lng: coords.longitude } : null
      ),
    enabled: Boolean(newsId),
  });

  if (isLoading) {
    return (
      <View style={styles.center}>
        <LoadingIndicator message="Loading news details & verification data..." />
      </View>
    );
  }

  if (isError || !news) {
    return (
      <View style={styles.center}>
        <ErrorMessage
          message={
            error instanceof Error ? error.message : 'Unable to load this news item.'
          }
        />
        <PrimaryButton label="Retry" onPress={() => refetch()} />
      </View>
    );
  }

  const summary = news.verification_summary;
  const distanceLabel = formatDistanceLabel(news.distance_meters);

  return (
    <View style={styles.root}>
      <ScrollView contentContainerStyle={styles.container}>
        <View style={styles.headerCard}>
          <View style={styles.topRow}>
            <Text style={styles.categoryTag}>{news.category.replace('_', ' ')}</Text>
            <VerificationStatusPill status={news.official_verification_status} />
          </View>

          <Text style={styles.title}>{news.title}</Text>

          <View style={styles.metaRow}>
            <Ionicons name="location" size={16} color={COLORS.pinterestRed} />
            <Text style={styles.metaText}>{news.event_location_label}</Text>
            {distanceLabel ? (
              <Text style={styles.distanceChip}>{distanceLabel}</Text>
            ) : null}
          </View>

          <Text style={styles.policyMeta}>
            Local verification zone: Within {(news.verification_radius_meters / 1000).toFixed(1)}{' '}
            km of event • Source: {news.source_name}
          </Text>

          <Text style={styles.body}>{news.body}</Text>
        </View>

        <View style={styles.aiCard}>
          <View style={styles.sectionTitleRow}>
            <Ionicons name="sparkles" size={18} color={COLORS.pinterestRed} />
            <Text style={styles.sectionTitle}>AI Credibility Analysis (Separate)</Text>
          </View>
          <Text style={styles.aiVerdict}>
            Verdict: {news.ai_verdict.replace('_', ' ')} (
            {Math.round(news.ai_confidence * 100)}% confidence)
          </Text>
          <Text style={styles.aiSummary}>{news.ai_summary}</Text>
        </View>

        <View style={styles.resultsCard}>
          <Text style={styles.sectionTitle}>Location-Based Verification Results</Text>
          <Text style={styles.resultsNote}>
            Community responses never automatically mark news TRUE or FALSE; official
            status is reviewed separately.
          </Text>

          <View style={styles.metricsGrid}>
            <View style={styles.metricBox}>
              <Text style={styles.metricValue}>
                {summary.total_eligible_participants}
              </Text>
              <Text style={styles.metricLabel}>Eligible Participants</Text>
            </View>
            <View style={styles.metricBox}>
              <Text style={styles.metricValue}>{summary.total_responses}</Text>
              <Text style={styles.metricLabel}>Total Responses</Text>
            </View>
            <View style={[styles.metricBox, styles.supportBox]}>
              <Text style={styles.metricValue}>{summary.supporting_responses}</Text>
              <Text style={styles.metricLabel}>Supporting</Text>
            </View>
            <View style={[styles.metricBox, styles.contradictBox]}>
              <Text style={styles.metricValue}>{summary.contradicting_responses}</Text>
              <Text style={styles.metricLabel}>Contradicting</Text>
            </View>
          </View>
        </View>

        {news.my_verification ? (
          <View style={styles.myResponseCard}>
            <Text style={styles.myResponseTitle}>
              Your Local Verification ({news.my_verification.distance_bucket})
            </Text>
            <Text style={styles.myResponseBody}>
              Response: {news.my_verification.response_type.replace('_', ' ')}
            </Text>
            {news.my_verification.explanation ? (
              <Text style={styles.myResponseSub}>{news.my_verification.explanation}</Text>
            ) : null}
            <PrimaryButton
              label="Update My Verification"
              variant="outline"
              onPress={() => setVerifyOpen(true)}
            />
          </View>
        ) : (
          <PrimaryButton
            label="Verify This News"
            onPress={() => setVerifyOpen(true)}
          />
        )}

        <View style={styles.evidenceCard}>
          <Text style={styles.sectionTitle}>
            Submitted Evidence ({summary.evidence_items?.length ?? 0})
          </Text>
          {(summary.evidence_items ?? []).length === 0 ? (
            <Text style={styles.emptyEvidence}>
              No local explanations or evidence submitted yet.
            </Text>
          ) : (
            (summary.evidence_items ?? []).map((ev) => (
              <View key={ev.id} style={styles.evidenceItem}>
                <View style={styles.evidenceTop}>
                  <Text style={styles.evidenceType}>
                    {ev.response_type.replace('_', ' ')}
                  </Text>
                  <Text style={styles.evidenceAuthor}>{ev.submitted_by_label}</Text>
                </View>
                {ev.explanation ? (
                  <Text style={styles.evidenceBody}>{ev.explanation}</Text>
                ) : null}
                {ev.evidence_note ? (
                  <Text style={styles.evidenceSub}>Note: {ev.evidence_note}</Text>
                ) : null}
                {ev.evidence_url ? (
                  <Text style={styles.evidenceLink}>{ev.evidence_url}</Text>
                ) : null}
              </View>
            ))
          )}
        </View>
      </ScrollView>

      <LocationVerifyModal
        visible={verifyOpen}
        news={news}
        isUpdate={Boolean(news.my_verification)}
        onClose={() => setVerifyOpen(false)}
        onVerifiedSuccess={() => {
          queryClient.invalidateQueries({ queryKey: ['news-detail', newsId] });
          queryClient.invalidateQueries({ queryKey: ['news-feed'] });
        }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: COLORS.white,
  },
  center: {
    flex: 1,
    backgroundColor: COLORS.white,
    padding: SPACING.md,
    justifyContent: 'center',
    gap: SPACING.md,
  },
  container: {
    padding: SPACING.md,
    gap: SPACING.md,
    paddingBottom: SPACING.xl,
  },
  headerCard: {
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
  },
  categoryTag: {
    fontFamily: FONTS.headingOswald,
    fontSize: 12,
    color: COLORS.pinterestRed,
  },
  title: {
    fontFamily: FONTS.headingOswald,
    fontSize: 21,
    lineHeight: 28,
    color: COLORS.ink,
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: 6,
  },
  metaText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13.5,
    color: COLORS.ink,
  },
  distanceChip: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12,
    color: COLORS.pinterestRedDark,
    backgroundColor: COLORS.pinterestTint,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: RADII.pill,
  },
  policyMeta: {
    fontFamily: FONTS.body,
    fontSize: 12,
    color: COLORS.inkMuted,
  },
  body: {
    fontFamily: FONTS.body,
    fontSize: 14.5,
    lineHeight: 22,
    color: COLORS.ink,
  },
  aiCard: {
    backgroundColor: COLORS.pinterestBlush,
    borderRadius: RADII.lg,
    borderWidth: 1.5,
    borderColor: COLORS.pinterestRed,
    padding: SPACING.md,
    gap: 6,
  },
  sectionTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  sectionTitle: {
    fontFamily: FONTS.headingOswald,
    fontSize: 16,
    color: COLORS.ink,
  },
  aiVerdict: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13.5,
    color: COLORS.pinterestRedDark,
  },
  aiSummary: {
    fontFamily: FONTS.body,
    fontSize: 13.5,
    lineHeight: 20,
    color: COLORS.ink,
  },
  resultsCard: {
    backgroundColor: COLORS.white,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.ink,
    padding: SPACING.md,
    gap: SPACING.sm,
  },
  resultsNote: {
    fontFamily: FONTS.body,
    fontSize: 12.5,
    color: COLORS.inkMuted,
  },
  metricsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  metricBox: {
    width: '48%',
    borderRadius: RADII.md,
    borderWidth: 1.5,
    borderColor: COLORS.ink,
    backgroundColor: COLORS.white,
    padding: 12,
    gap: 2,
  },
  supportBox: {
    backgroundColor: '#effbe8',
  },
  contradictBox: {
    backgroundColor: COLORS.pinterestBlush,
  },
  metricValue: {
    fontFamily: FONTS.headingOswald,
    fontSize: 22,
    color: COLORS.ink,
  },
  metricLabel: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12,
    color: COLORS.inkMuted,
  },
  myResponseCard: {
    backgroundColor: COLORS.statusVerifiedBg,
    borderRadius: RADII.md,
    borderWidth: 2,
    borderColor: COLORS.ink,
    padding: SPACING.md,
    gap: 4,
  },
  myResponseTitle: {
    fontFamily: FONTS.headingOswald,
    fontSize: 15,
    color: COLORS.ink,
  },
  myResponseBody: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13.5,
    color: COLORS.ink,
  },
  myResponseSub: {
    fontFamily: FONTS.body,
    fontSize: 13,
    color: COLORS.ink,
  },
  evidenceCard: {
    backgroundColor: COLORS.white,
    borderRadius: RADII.lg,
    borderWidth: 1.5,
    borderColor: COLORS.lineSoft,
    padding: SPACING.md,
    gap: SPACING.sm,
  },
  emptyEvidence: {
    fontFamily: FONTS.body,
    fontSize: 13,
    color: COLORS.inkMuted,
  },
  evidenceItem: {
    borderTopWidth: 1,
    borderTopColor: COLORS.lineSoft,
    paddingTop: 10,
    gap: 4,
  },
  evidenceTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 8,
  },
  evidenceType: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12.5,
    color: COLORS.pinterestRed,
  },
  evidenceAuthor: {
    fontFamily: FONTS.body,
    fontSize: 12,
    color: COLORS.inkMuted,
  },
  evidenceBody: {
    fontFamily: FONTS.body,
    fontSize: 13.5,
    color: COLORS.ink,
  },
  evidenceSub: {
    fontFamily: FONTS.body,
    fontSize: 12.5,
    color: COLORS.inkMuted,
  },
  evidenceLink: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12,
    color: COLORS.pinterestRedDark,
    textDecorationLine: 'underline',
  },
});
