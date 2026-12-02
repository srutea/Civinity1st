import { Ionicons } from '@expo/vector-icons';
import { zodResolver } from '@hookform/resolvers/zod';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import {
  KeyboardAvoidingView,
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import { OTPInput } from '../../src/components/auth/OTPInput';
import { PhoneNumberInput } from '../../src/components/auth/PhoneNumberInput';
import { ErrorMessage } from '../../src/components/common/ErrorMessage';
import { LoadingIndicator } from '../../src/components/common/LoadingIndicator';
import { PrimaryButton } from '../../src/components/common/PrimaryButton';
import { COLORS, FONTS, RADII, SPACING } from '../../src/constants/theme';
import { AuthServiceError, authService } from '../../src/services/auth';
import { useAuthStore } from '../../src/store/authStore';
import { IdentityType } from '../../src/types/auth';
import { normalizeBangladeshPhoneToE164 } from '../../src/utils/phone';
import { otpSchema, phoneOnlySchema } from '../../src/utils/validation';

interface PhoneEditValues {
  phoneNumber: string;
}

export default function VerifyIdentityScreen() {
  const router = useRouter();
  const pendingRegistrationId = useAuthStore((s) => s.pendingRegistrationId);
  const params = useLocalSearchParams<{
    registrationId?: string;
    identityType?: IdentityType;
    identityMasked?: string;
    maskedPhone?: string;
    cooldown?: string;
  }>();

  const registrationId = params.registrationId ?? pendingRegistrationId ?? '';
  const identityType: IdentityType =
    params.identityType === 'BIRTH_CERTIFICATE' ? 'BIRTH_CERTIFICATE' : 'NID';
  const identityMasked = params.identityMasked ?? '******';

  const [maskedPhone, setMaskedPhone] = useState(params.maskedPhone ?? '******');
  const [otp, setOtp] = useState('');
  const [otpError, setOtpError] = useState<string | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);
  const [isVerifying, setIsVerifying] = useState(false);
  const [isResending, setIsResending] = useState(false);
  const [countdown, setCountdown] = useState(Number(params.cooldown ?? 60) || 60);

  const [editPhoneOpen, setEditPhoneOpen] = useState(false);
  const [editPhoneError, setEditPhoneError] = useState<string | null>(null);
  const [isUpdatingPhone, setIsUpdatingPhone] = useState(false);

  const {
    control,
    handleSubmit: handlePhoneSubmit,
    reset: resetPhoneForm,
    formState: { errors: phoneErrors },
  } = useForm<PhoneEditValues>({
    resolver: zodResolver(phoneOnlySchema),
    defaultValues: { phoneNumber: '' },
  });

  useEffect(() => {
    if (countdown <= 0) {
      return;
    }
    const timer = setInterval(() => {
      setCountdown((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [countdown]);

  const handleVerifyOtp = async () => {
    setServerError(null);
    const parsed = otpSchema.safeParse({ otp });
    if (!parsed.success) {
      setOtpError(parsed.error.issues[0]?.message ?? 'Enter the 6-digit OTP.');
      return;
    }
    if (!registrationId) {
      setServerError('Registration reference is missing. Please register again.');
      return;
    }

    setOtpError(null);
    setIsVerifying(true);
    try {
      const result = await authService.verifyRegistrationOtp({
        registration_id: registrationId,
        otp: parsed.data.otp,
      });

      const statusData = await authService.getRegistrationStatus(registrationId);

      router.replace({
        pathname: '/registration-status',
        params: {
          status: statusData.identity_verification_status,
          phoneVerified: String(result.phone_verified),
          registrationId,
          identityType: statusData.identity_type,
          identityMasked: statusData.identity_masked,
        },
      });
    } catch (err) {
      if (err instanceof AuthServiceError) {
        setServerError(err.message);
      } else {
        setServerError('Unable to verify OTP. Please try again.');
      }
    } finally {
      setIsVerifying(false);
    }
  };

  const handleResend = async () => {
    if (countdown > 0 || isResending || !registrationId) {
      return;
    }
    setServerError(null);
    setIsResending(true);
    try {
      const res = await authService.resendOtp(registrationId);
      setMaskedPhone(res.masked_phone);
      setCountdown(res.resend_cooldown);
      setOtp('');
    } catch (err) {
      if (err instanceof AuthServiceError) {
        setServerError(err.message);
      } else {
        setServerError('Could not resend OTP right now.');
      }
    } finally {
      setIsResending(false);
    }
  };

  const onSavePhone = async (values: PhoneEditValues) => {
    setEditPhoneError(null);
    const normalized = normalizeBangladeshPhoneToE164(values.phoneNumber);
    if (!normalized) {
      setEditPhoneError('Enter a valid Bangladesh phone number.');
      return;
    }

    setIsUpdatingPhone(true);
    try {
      const res = await authService.updateRegistrationPhone({
        registration_id: registrationId,
        phone_number: normalized,
      });
      setMaskedPhone(res.masked_phone);
      setCountdown(res.resend_cooldown);
      setOtp('');
      setServerError(null);
      setEditPhoneOpen(false);
    } catch (err) {
      if (err instanceof AuthServiceError) {
        setEditPhoneError(err.message);
      } else {
        setEditPhoneError('Unable to update phone number.');
      }
    } finally {
      setIsUpdatingPhone(false);
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.flex}
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
    >
      <ScrollView
        contentContainerStyle={styles.container}
        keyboardShouldPersistTaps="handled"
      >
        <View style={styles.summaryCard}>
          <Text style={styles.cardTag}>PHONE & IDENTITY CHECK</Text>
          <View style={styles.summaryRow}>
            <Text style={styles.summaryLabel}>Document Type</Text>
            <Text style={styles.summaryValue}>
              {identityType === 'NID' ? 'National ID (NID)' : 'Birth Certificate'}
            </Text>
          </View>
          <View style={styles.summaryRow}>
            <Text style={styles.summaryLabel}>Identity Number</Text>
            <Text style={styles.summaryValue}>{identityMasked}</Text>
          </View>
          <View style={styles.summaryRow}>
            <Text style={styles.summaryLabel}>Registered Phone</Text>
            <Text style={styles.summaryValue}>{maskedPhone}</Text>
          </View>

          <Pressable
            onPress={() => {
              resetPhoneForm({ phoneNumber: '' });
              setEditPhoneError(null);
              setEditPhoneOpen(true);
            }}
            style={styles.editPhoneBtn}
          >
            <Ionicons name="create-outline" size={16} color={COLORS.chocopie} />
            <Text style={styles.editPhoneText}>Edit Phone Number</Text>
          </Pressable>
        </View>

        <View style={styles.infoNotice}>
          <Ionicons name="shield-half-outline" size={18} color={COLORS.chocopie} />
          <Text style={styles.infoNoticeText}>
            Confirming your phone OTP verifies your mobile number only. Official identity
            verification is reviewed separately.
          </Text>
        </View>

        <ErrorMessage message={serverError} />

        <View style={styles.otpCard}>
          <OTPInput
            value={otp}
            onChange={(next) => {
              setOtp(next);
              if (otpError) {
                setOtpError(null);
              }
            }}
            error={otpError ?? undefined}
            disabled={isVerifying}
          />

          <View style={styles.resendRow}>
            <Text style={styles.countdownText}>
              {countdown > 0
                ? `Resend available in ${countdown}s`
                : 'Did not receive the code?'}
            </Text>
            <Pressable
              onPress={handleResend}
              disabled={countdown > 0 || isResending}
            >
              <Text
                style={[
                  styles.resendLink,
                  (countdown > 0 || isResending) && styles.resendDisabled,
                ]}
              >
                {isResending ? 'Sending...' : 'Resend OTP'}
              </Text>
            </Pressable>
          </View>
        </View>

        {isVerifying ? <LoadingIndicator message="Verifying OTP code..." /> : null}

        <PrimaryButton
          label="Verify"
          loading={isVerifying}
          onPress={handleVerifyOtp}
        />
      </ScrollView>

      <Modal
        visible={editPhoneOpen}
        transparent
        animationType="slide"
        onRequestClose={() => setEditPhoneOpen(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={styles.modalCard}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Edit Phone Number</Text>
              <Pressable onPress={() => setEditPhoneOpen(false)} hitSlop={10}>
                <Ionicons name="close" size={22} color={COLORS.chocopie} />
              </Pressable>
            </View>
            <View style={styles.modalBody}>
              <ErrorMessage message={editPhoneError} />
              <Controller
                control={control}
                name="phoneNumber"
                render={({ field: { value, onChange, onBlur } }) => (
                  <PhoneNumberInput
                    value={value}
                    onChangeText={onChange}
                    onBlur={onBlur}
                    error={phoneErrors.phoneNumber?.message}
                    helperText="We will send a fresh 6-digit OTP to this updated number."
                  />
                )}
              />
              <PrimaryButton
                label="Update & Resend OTP"
                loading={isUpdatingPhone}
                onPress={handlePhoneSubmit(onSavePhone)}
              />
            </View>
          </View>
        </View>
      </Modal>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
    backgroundColor: COLORS.skyBlue,
  },
  container: {
    padding: SPACING.md,
    gap: SPACING.md,
    paddingBottom: SPACING.xl,
  },
  summaryCard: {
    backgroundColor: COLORS.butter,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    padding: SPACING.md,
    gap: 8,
  },
  cardTag: {
    fontFamily: FONTS.subheadingOswald,
    fontSize: 12,
    letterSpacing: 0.8,
    color: COLORS.chocopie,
  },
  summaryRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: SPACING.sm,
  },
  summaryLabel: {
    fontFamily: FONTS.body,
    fontSize: 14,
    color: COLORS.textSecondary,
  },
  summaryValue: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 14,
    color: COLORS.chocopie,
  },
  editPhoneBtn: {
    alignSelf: 'flex-start',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: COLORS.lavender,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: RADII.pill,
    borderWidth: 1.5,
    borderColor: COLORS.chocopie,
    marginTop: 4,
  },
  editPhoneText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 13,
    color: COLORS.chocopie,
  },
  infoNotice: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 8,
    backgroundColor: COLORS.lavenderSoft,
    borderRadius: RADII.md,
    borderWidth: 1.5,
    borderColor: COLORS.chocopie,
    padding: SPACING.sm,
  },
  infoNoticeText: {
    flex: 1,
    fontFamily: FONTS.body,
    fontSize: 13,
    color: COLORS.chocopie,
  },
  otpCard: {
    backgroundColor: COLORS.surface,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    padding: SPACING.md,
    gap: SPACING.md,
  },
  resendRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  countdownText: {
    fontFamily: FONTS.body,
    fontSize: 13.5,
    color: COLORS.textSecondary,
  },
  resendLink: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 14,
    color: COLORS.chocopie,
    textDecorationLine: 'underline',
  },
  resendDisabled: {
    opacity: 0.45,
    textDecorationLine: 'none',
  },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(17, 17, 17, 0.45)',
    justifyContent: 'center',
    padding: SPACING.md,
  },
  modalCard: {
    backgroundColor: COLORS.surface,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    overflow: 'hidden',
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
    gap: SPACING.md,
  },
});
