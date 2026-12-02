import { useLocalSearchParams, useRouter } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { StatusCard } from '../../src/components/auth/StatusCard';
import { ErrorMessage } from '../../src/components/common/ErrorMessage';
import { LoadingIndicator } from '../../src/components/common/LoadingIndicator';
import { PrimaryButton } from '../../src/components/common/PrimaryButton';
import { COLORS, FONTS, RADII, SPACING } from '../../src/constants/theme';
import { AuthServiceError, authService } from '../../src/services/auth';
import { useAuthStore } from '../../src/store/authStore';
import { IdentityType, IdentityVerificationStatus } from '../../src/types/auth';

function parseStatus(raw?: string): IdentityVerificationStatus {
  if (raw === 'VERIFIED' || raw === 'REJECTED') {
    return raw;
  }
  return 'PENDING';
}

export default function RegistrationStatusScreen() {
  const router = useRouter();
  const pendingRegistrationId = useAuthStore((s) => s.pendingRegistrationId);
  const params = useLocalSearchParams<{
    status?: string;
    phoneVerified?: string;
    registrationId?: string;
    identityType?: IdentityType;
    identityMasked?: string;
  }>();

  const registrationId = params.registrationId ?? pendingRegistrationId ?? '';

  const [status, setStatus] = useState<IdentityVerificationStatus>(
    parseStatus(params.status)
  );
  const [phoneVerified, setPhoneVerified] = useState(params.phoneVerified === 'true');
  const [identityType, setIdentityType] = useState<IdentityType>(
    params.identityType === 'BIRTH_CERTIFICATE' ? 'BIRTH_CERTIFICATE' : 'NID'
  );
  const [identityMasked, setIdentityMasked] = useState(params.identityMasked ?? '');
  const [rejectionReason, setRejectionReason] = useState<string>('');
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleRefreshStatus = useCallback(async () => {
    if (!registrationId) {
      return;
    }
    setError(null);
    setRefreshing(true);
    try {
      const res = await authService.getRegistrationStatus(registrationId);
      setStatus(res.identity_verification_status);
      setPhoneVerified(res.phone_verified);
      setIdentityType(res.identity_type);
      setIdentityMasked(res.identity_masked);
      setRejectionReason(res.rejection_reason ?? '');
    } catch (err) {
      if (err instanceof AuthServiceError) {
        setError(err.message);
      } else {
        setError('Unable to check verification status right now.');
      }
    } finally {
      setRefreshing(false);
    }
  }, [registrationId]);

  useEffect(() => {
    if (registrationId) {
      handleRefreshStatus();
    }
  }, [registrationId, handleRefreshStatus]);

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <StatusCard
        status={status}
        phoneVerifiedNote={phoneVerified}
        subtitle={
          identityMasked
            ? `${identityType === 'BIRTH_CERTIFICATE' ? 'Birth Certificate' : 'National ID (NID)'}: ${identityMasked}`
            : undefined
        }
      />

      {refreshing ? <LoadingIndicator message="Fetching latest verification status..." /> : null}
      <ErrorMessage message={error} />

      <View style={styles.nextCard}>
        <Text style={styles.nextHeading}>Next Steps</Text>
        {status === 'PENDING' ? (
          <Text style={styles.nextBody}>
            Our verification system is validating your identity record. Once approved, you
            can sign in without a password using your NID or Birth Certificate number.
          </Text>
        ) : status === 'VERIFIED' ? (
          <Text style={styles.nextBody}>
            You can now sign in with your National ID or Birth Certificate number and a
            mobile OTP to view and report verified local news.
          </Text>
        ) : (
          <Text style={styles.nextBody}>
            {rejectionReason
              ? `Reason: ${rejectionReason}`
              : 'Please verify that your document number and phone details match official records before submitting a new registration.'}
          </Text>
        )}
      </View>

      <View style={styles.actions}>
        {status === 'PENDING' && registrationId ? (
          <PrimaryButton
            label="Check Status Again"
            variant="lavender"
            loading={refreshing}
            onPress={handleRefreshStatus}
          />
        ) : null}

        {status === 'VERIFIED' ? (
          <PrimaryButton
            label="Continue to Secure Login"
            variant="primary"
            onPress={() => router.replace('/login')}
          />
        ) : null}

        {status === 'REJECTED' ? (
          <PrimaryButton
            label="Register Again"
            variant="primary"
            onPress={() => router.replace('/register')}
          />
        ) : null}

        <PrimaryButton
          label="Back to Welcome"
          variant="outline"
          onPress={() => router.replace('/welcome')}
        />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flexGrow: 1,
    padding: SPACING.md,
    gap: SPACING.md,
    backgroundColor: COLORS.skyBlue,
  },
  nextCard: {
    backgroundColor: COLORS.surface,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    padding: SPACING.md,
    gap: 6,
  },
  nextHeading: {
    fontFamily: FONTS.headingOswald,
    fontSize: 18,
    color: COLORS.chocopie,
  },
  nextBody: {
    fontFamily: FONTS.body,
    fontSize: 14,
    lineHeight: 21,
    color: COLORS.textSecondary,
  },
  actions: {
    gap: SPACING.sm,
    marginTop: 'auto',
    paddingBottom: SPACING.md,
  },
});
