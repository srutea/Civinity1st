import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import {
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';
import { captureForegroundLocation } from '../../services/location/gpsService';
import { NewsServiceError, newsService } from '../../services/news/newsService';
import {
  EligibilityCheckResponse,
  NewsItemSummary,
  VerificationResponseType,
} from '../../types/news';
import { ErrorMessage } from '../common/ErrorMessage';
import { LoadingIndicator } from '../common/LoadingIndicator';
import { PrimaryButton } from '../common/PrimaryButton';

interface LocationVerifyModalProps {
  visible: boolean;
  news: NewsItemSummary | null;
  isUpdate?: boolean;
  onClose: () => void;
  onVerifiedSuccess: () => void;
}

const VERIFICATION_OPTIONS: {
  value: VerificationResponseType;
  label: string;
  requiresExplanation: boolean;
}[] = [
  {
    value: 'WITNESSED',
    label: 'I witnessed this event.',
    requiresExplanation: false,
  },
  {
    value: 'ACCURATE',
    label: 'This information is accurate.',
    requiresExplanation: false,
  },
  {
    value: 'MISLEADING',
    label: 'This information is misleading.',
    requiresExplanation: true,
  },
  {
    value: 'INCORRECT',
    label: 'This information is incorrect.',
    requiresExplanation: true,
  },
  {
    value: 'ADDITIONAL_EVIDENCE',
    label: 'I have additional evidence.',
    requiresExplanation: true,
  },
];

export function LocationVerifyModal({
  visible,
  news,
  isUpdate = false,
  onClose,
  onVerifiedSuccess,
}: LocationVerifyModalProps) {
  const router = useRouter();
  const [stage, setStage] = useState<'LOCATING' | 'RESULT' | 'SUBMITTED'>('LOCATING');
  const [eligibility, setEligibility] = useState<EligibilityCheckResponse | null>(null);
  const [gpsFix, setGpsFix] = useState<{
    latitude: number;
    longitude: number;
    accuracy_meters: number;
    timestamp: string;
  } | null>(null);

  const [selectedOption, setSelectedOption] =
    useState<VerificationResponseType>('WITNESSED');
  const [explanation, setExplanation] = useState('');
  const [evidenceNote, setEvidenceNote] = useState('');
  const [evidenceUrl, setEvidenceUrl] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const runEligibilityCheck = async () => {
    if (!news) return;
    setStage('LOCATING');
    setError(null);
    setEligibility(null);

    const gps = await captureForegroundLocation();
    if (!gps.ok) {
      setError(gps.message);
      setStage('RESULT');
      return;
    }

    const fix = {
      latitude: gps.coords.latitude,
      longitude: gps.coords.longitude,
      accuracy_meters: gps.coords.accuracyMeters,
      timestamp: String(gps.coords.capturedAt),
    };
    setGpsFix(fix);

    try {
      const report = await newsService.checkVerificationEligibility(news.id, fix);
      if (isUpdate && report.reason_code === 'ALREADY_SUBMITTED') {
        setEligibility({
          ...report,
          eligible: true,
          reason_code: 'ELIGIBLE',
          message: 'Updating your existing local verification response.',
        });
      } else {
        setEligibility(report);
      }
      setStage('RESULT');
    } catch (err) {
      setError(
        err instanceof NewsServiceError
          ? err.message
          : 'Unable to check location verification eligibility.'
      );
      setStage('RESULT');
    }
  };

  useEffect(() => {
    if (visible && news) {
      setExplanation('');
      setEvidenceNote('');
      setEvidenceUrl('');
      setSelectedOption('WITNESSED');
      runEligibilityCheck();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [visible, news?.id]);

  const handleSubmit = async () => {
    if (!news) return;
    setError(null);

    const optMeta = VERIFICATION_OPTIONS.find((o) => o.value === selectedOption);
    if (
      optMeta?.requiresExplanation &&
      explanation.trim().length < 10 &&
      !evidenceUrl.trim() &&
      !evidenceNote.trim()
    ) {
      setError(
        'Please provide at least 10 characters of explanation or supporting evidence for this option.'
      );
      return;
    }

    setSubmitting(true);
    try {
      // Request fresh foreground GPS at submission time when available
      const fresh = await captureForegroundLocation();
      const coords = fresh.ok
        ? {
            latitude: fresh.coords.latitude,
            longitude: fresh.coords.longitude,
            accuracy_meters: fresh.coords.accuracyMeters,
            timestamp: String(fresh.coords.capturedAt),
          }
        : gpsFix;

      if (!coords) {
        setError('Foreground GPS fix is required to submit local verification.');
        setSubmitting(false);
        return;
      }

      await newsService.submitLocationVerification(
        news.id,
        {
          ...coords,
          response_type: selectedOption,
          explanation: explanation.trim(),
          evidence_note: evidenceNote.trim(),
          evidence_url: evidenceUrl.trim(),
        },
        isUpdate
      );

      setStage('SUBMITTED');
      onVerifiedSuccess();
    } catch (err) {
      setError(
        err instanceof NewsServiceError
          ? err.message
          : 'Unable to submit local verification right now.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      visible={visible}
      transparent
      animationType="slide"
      onRequestClose={onClose}
    >
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <View style={styles.header}>
            <Text style={styles.title}>Local News Verification</Text>
            <Pressable onPress={onClose} hitSlop={10}>
              <Ionicons name="close" size={22} color={COLORS.ink} />
            </Pressable>
          </View>

          <ScrollView contentContainerStyle={styles.body} keyboardShouldPersistTaps="handled">
            {news ? (
              <View style={styles.eventBanner}>
                <Ionicons name="location" size={16} color={COLORS.pinterestRed} />
                <Text style={styles.eventText}>{news.event_location_label}</Text>
              </View>
            ) : null}

            {stage === 'LOCATING' ? (
              <LoadingIndicator message="Obtaining fresh foreground GPS & checking eligibility..." />
            ) : stage === 'SUBMITTED' ? (
              <View style={styles.successCard}>
                <Ionicons name="checkmark-circle" size={32} color={COLORS.ink} />
                <Text style={styles.successTitle}>Local Verification Recorded</Text>
                <Text style={styles.successText}>
                  Thank you. Your local community response has been logged alongside AI
                  analysis and human verification review.
                </Text>
                <PrimaryButton label="Done" onPress={onClose} />
              </View>
            ) : (
              <>
                <ErrorMessage message={error} />

                {eligibility && !eligibility.eligible ? (
                  <View style={styles.ineligibleBox}>
                    <View style={styles.ineligibleTop}>
                      <Ionicons
                        name="information-circle"
                        size={22}
                        color={COLORS.pinterestRedDark}
                      />
                      <Text style={styles.ineligibleTitle}>
                        Local Verification Unavailable
                      </Text>
                    </View>
                    <Text style={styles.ineligibleBody}>{eligibility.message}</Text>
                    <Text style={styles.ineligibleMeta}>
                      Distance zone: {eligibility.distance_bucket} • Required radius:{' '}
                      {(eligibility.required_radius_meters / 1000).toFixed(1)} km
                    </Text>

                    {eligibility.reason_code === 'UNVERIFIED_CITIZEN' ? (
                      <PrimaryButton
                        label="Sign In as Verified Citizen"
                        onPress={() => {
                          onClose();
                          router.push('/login');
                        }}
                      />
                    ) : (
                      <PrimaryButton
                        label="Refresh GPS & Retry"
                        variant="secondary"
                        onPress={runEligibilityCheck}
                      />
                    )}
                  </View>
                ) : null}

                {eligibility?.eligible ? (
                  <View style={styles.formSection}>
                    <View style={styles.eligibleBanner}>
                      <Ionicons
                        name="shield-checkmark"
                        size={18}
                        color={COLORS.ink}
                      />
                      <Text style={styles.eligibleText}>{eligibility.message}</Text>
                    </View>

                    <Text style={styles.sectionLabel}>Select Verification Response</Text>
                    {VERIFICATION_OPTIONS.map((option) => {
                      const active = selectedOption === option.value;
                      return (
                        <Pressable
                          key={option.value}
                          onPress={() => setSelectedOption(option.value)}
                          style={[
                            styles.optionCard,
                            active && styles.optionCardActive,
                          ]}
                        >
                          <View
                            style={[
                              styles.radioOuter,
                              active && styles.radioOuterActive,
                            ]}
                          >
                            {active ? <View style={styles.radioInner} /> : null}
                          </View>
                          <Text style={styles.optionLabel}>{option.label}</Text>
                        </Pressable>
                      );
                    })}

                    <Text style={styles.sectionLabel}>
                      Explanation{' '}
                      {VERIFICATION_OPTIONS.find((o) => o.value === selectedOption)
                        ?.requiresExplanation
                        ? '(Required)'
                        : '(Optional)'}
                    </Text>
                    <TextInput
                      value={explanation}
                      onChangeText={setExplanation}
                      placeholder="Describe what you observed on-site or why the claim is accurate/misleading..."
                      placeholderTextColor={COLORS.inkMuted}
                      multiline
                      numberOfLines={3}
                      style={styles.textArea}
                    />

                    <Text style={styles.sectionLabel}>
                      Supporting Evidence Note / Source Link (Optional)
                    </Text>
                    <TextInput
                      value={evidenceNote}
                      onChangeText={setEvidenceNote}
                      placeholder="Short note about photo, notice, or eyewitness context"
                      placeholderTextColor={COLORS.inkMuted}
                      style={styles.input}
                    />
                    <TextInput
                      value={evidenceUrl}
                      onChangeText={setEvidenceUrl}
                      placeholder="https://official-source-or-evidence-link"
                      placeholderTextColor={COLORS.inkMuted}
                      autoCapitalize="none"
                      keyboardType="url"
                      style={styles.input}
                    />

                    <PrimaryButton
                      label="Submit Local Verification"
                      loading={submitting}
                      onPress={handleSubmit}
                    />
                  </View>
                ) : !eligibility && error ? (
                  <PrimaryButton
                    label="Retry GPS Check"
                    variant="secondary"
                    onPress={runEligibilityCheck}
                  />
                ) : null}
              </>
            )}
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(17, 17, 17, 0.5)',
    justifyContent: 'flex-end',
  },
  sheet: {
    backgroundColor: COLORS.white,
    borderTopLeftRadius: RADII.lg,
    borderTopRightRadius: RADII.lg,
    borderTopWidth: 2,
    borderColor: COLORS.ink,
    maxHeight: '90%',
  },
  header: {
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.md,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.lineSoft,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  title: {
    fontFamily: FONTS.headingOswald,
    fontSize: 18,
    color: COLORS.ink,
  },
  body: {
    padding: SPACING.md,
    gap: SPACING.md,
    paddingBottom: SPACING.xl,
  },
  eventBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: COLORS.pinterestBlush,
    borderRadius: RADII.pill,
    paddingHorizontal: 12,
    paddingVertical: 6,
    alignSelf: 'flex-start',
  },
  eventText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12.5,
    color: COLORS.ink,
  },
  ineligibleBox: {
    backgroundColor: COLORS.pinterestBlush,
    borderRadius: RADII.md,
    borderWidth: 1.5,
    borderColor: COLORS.pinterestRed,
    padding: SPACING.md,
    gap: SPACING.sm,
  },
  ineligibleTop: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  ineligibleTitle: {
    fontFamily: FONTS.headingOswald,
    fontSize: 16,
    color: COLORS.pinterestRedDark,
  },
  ineligibleBody: {
    fontFamily: FONTS.body,
    fontSize: 13.5,
    lineHeight: 20,
    color: COLORS.ink,
  },
  ineligibleMeta: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12,
    color: COLORS.inkMuted,
  },
  formSection: {
    gap: SPACING.sm,
  },
  eligibleBanner: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 8,
    backgroundColor: COLORS.statusVerifiedBg,
    borderRadius: RADII.md,
    borderWidth: 1.5,
    borderColor: COLORS.ink,
    padding: SPACING.sm,
  },
  eligibleText: {
    flex: 1,
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13,
    color: COLORS.ink,
  },
  sectionLabel: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13.5,
    color: COLORS.ink,
    marginTop: 4,
  },
  optionCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    padding: 12,
    borderRadius: RADII.md,
    borderWidth: 1.5,
    borderColor: COLORS.ink,
    backgroundColor: COLORS.white,
  },
  optionCardActive: {
    borderColor: COLORS.pinterestRed,
    backgroundColor: COLORS.pinterestTint,
  },
  radioOuter: {
    width: 18,
    height: 18,
    borderRadius: 9,
    borderWidth: 2,
    borderColor: COLORS.ink,
    alignItems: 'center',
    justifyContent: 'center',
  },
  radioOuterActive: {
    borderColor: COLORS.pinterestRed,
  },
  radioInner: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: COLORS.pinterestRed,
  },
  optionLabel: {
    flex: 1,
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13.5,
    color: COLORS.ink,
  },
  textArea: {
    borderWidth: 1.5,
    borderColor: COLORS.ink,
    borderRadius: RADII.md,
    padding: 12,
    minHeight: 86,
    textAlignVertical: 'top',
    fontFamily: FONTS.body,
    fontSize: 14,
    color: COLORS.ink,
  },
  input: {
    borderWidth: 1.5,
    borderColor: COLORS.ink,
    borderRadius: RADII.md,
    paddingHorizontal: 12,
    minHeight: 44,
    fontFamily: FONTS.body,
    fontSize: 14,
    color: COLORS.ink,
  },
  successCard: {
    backgroundColor: COLORS.statusVerifiedBg,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.ink,
    padding: SPACING.lg,
    alignItems: 'center',
    gap: SPACING.sm,
  },
  successTitle: {
    fontFamily: FONTS.headingOswald,
    fontSize: 18,
    color: COLORS.ink,
  },
  successText: {
    fontFamily: FONTS.body,
    fontSize: 13.5,
    textAlign: 'center',
    color: COLORS.ink,
  },
});
