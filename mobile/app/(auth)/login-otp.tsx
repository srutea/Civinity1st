import { Ionicons } from '@expo/vector-icons';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import { OTPInput } from '../../src/components/auth/OTPInput';
import { ErrorMessage } from '../../src/components/common/ErrorMessage';
import { LoadingIndicator } from '../../src/components/common/LoadingIndicator';
import { PrimaryButton } from '../../src/components/common/PrimaryButton';
import { COLORS, FONTS, RADII, SPACING } from '../../src/constants/theme';
import { AuthServiceError, authService } from '../../src/services/auth';
import { useAuthStore } from '../../src/store/authStore';
import { otpSchema } from '../../src/utils/validation';

export default function LoginOtpScreen() {
  const router = useRouter();
  const setSession = useAuthStore((s) => s.setSession);
  const refreshUser = useAuthStore((s) => s.refreshUser);

  const params = useLocalSearchParams<{
    loginReference?: string;
    maskedPhone?: string;
    cooldown?: string;
  }>();

  const [loginReference, setLoginReference] = useState(params.loginReference ?? '');
  const [maskedPhone, setMaskedPhone] = useState(params.maskedPhone ?? '****');

  const [otp, setOtp] = useState('');
  const [otpError, setOtpError] = useState<string | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);
  const [isVerifying, setIsVerifying] = useState(false);
  const [isResending, setIsResending] = useState(false);
  const [countdown, setCountdown] = useState(Number(params.cooldown ?? 60) || 60);

  useEffect(() => {
    if (countdown <= 0) {
      return;
    }
    const timer = setInterval(() => {
      setCountdown((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [countdown]);

  const handleVerifyAndLogin = async () => {
    setServerError(null);
    const parsed = otpSchema.safeParse({ otp });
    if (!parsed.success) {
      setOtpError(parsed.error.issues[0]?.message ?? 'Enter the 6-digit OTP.');
      return;
    }
    if (!loginReference) {
      setServerError('Login session expired. Please enter your identity number again.');
      return;
    }

    setOtpError(null);
    setIsVerifying(true);

    try {
      const response = await authService.verifyLoginOtp({
        login_reference: loginReference,
        otp: parsed.data.otp,
      });

      await setSession(response.tokens, response.user);
      try {
        await refreshUser();
      } catch {
        // Initial login response already contains verified user summary
      }
      router.replace('/');
    } catch (err) {
      if (err instanceof AuthServiceError) {
        setServerError(err.message);
      } else {
        setServerError('Login verification failed. Please try again.');
      }
    } finally {
      setIsVerifying(false);
    }
  };

  const handleResend = async () => {
    if (countdown > 0 || isResending || !loginReference) {
      return;
    }
    setServerError(null);
    setIsResending(true);
    try {
      const res = await authService.resendOtp(loginReference);
      setLoginReference(res.reference);
      setMaskedPhone(res.masked_phone);
      setCountdown(res.resend_cooldown);
      setOtp('');
    } catch (err) {
      if (err instanceof AuthServiceError) {
        setServerError(err.message);
      } else {
        setServerError('Unable to resend OTP right now.');
      }
    } finally {
      setIsResending(false);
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
        <View style={styles.headerCard}>
          <Text style={styles.heading}>Verify Your Identity</Text>
          <Text style={styles.subtitle}>
            Enter the 6-digit security code sent to your registered phone number:
          </Text>

          <View style={styles.phoneBadge}>
            <Ionicons name="call" size={16} color={COLORS.chocopie} />
            <Text style={styles.phoneBadgeText}>{maskedPhone}</Text>
          </View>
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
              {countdown > 0 ? `Resend in ${countdown}s` : 'Code not received?'}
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

        {isVerifying ? <LoadingIndicator message="Signing in securely..." /> : null}

        <PrimaryButton
          label="Verify & Login"
          loading={isVerifying}
          onPress={handleVerifyAndLogin}
        />

        <Pressable
          onPress={() => router.replace('/login')}
          style={styles.changeIdBtn}
        >
          <Ionicons name="arrow-back" size={16} color={COLORS.chocopie} />
          <Text style={styles.changeIdText}>Change Identity Number</Text>
        </Pressable>
      </ScrollView>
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
  headerCard: {
    backgroundColor: COLORS.butter,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    padding: SPACING.md,
    gap: 8,
  },
  heading: {
    fontFamily: FONTS.headingOswald,
    fontSize: 24,
    color: COLORS.chocopie,
  },
  subtitle: {
    fontFamily: FONTS.body,
    fontSize: 14,
    lineHeight: 20,
    color: COLORS.textSecondary,
  },
  phoneBadge: {
    alignSelf: 'flex-start',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: COLORS.lavender,
    borderRadius: RADII.pill,
    borderWidth: 1.5,
    borderColor: COLORS.chocopie,
    paddingHorizontal: 14,
    paddingVertical: 6,
    marginTop: 4,
  },
  phoneBadgeText: {
    fontFamily: FONTS.headingOswald,
    fontSize: 15,
    color: COLORS.chocopie,
    letterSpacing: 0.6,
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
  changeIdBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    paddingVertical: SPACING.xs,
  },
  changeIdText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 14,
    color: COLORS.chocopie,
    textDecorationLine: 'underline',
  },
});
