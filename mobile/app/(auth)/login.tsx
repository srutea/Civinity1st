import { Ionicons } from '@expo/vector-icons';
import { zodResolver } from '@hookform/resolvers/zod';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import { IdentityNumberInput } from '../../src/components/auth/IdentityNumberInput';
import { IdentityTypeSelector } from '../../src/components/auth/IdentityTypeSelector';
import { ErrorMessage } from '../../src/components/common/ErrorMessage';
import { LoadingIndicator } from '../../src/components/common/LoadingIndicator';
import { PrimaryButton } from '../../src/components/common/PrimaryButton';
import { COLORS, FONTS, RADII, SPACING } from '../../src/constants/theme';
import { AuthServiceError, authService } from '../../src/services/auth';
import {
  LoginFormValues,
  loginSchema,
  sanitizeIdentityNumber,
} from '../../src/utils/validation';

export default function LoginScreen() {
  const router = useRouter();
  const [serverError, setServerError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const {
    control,
    handleSubmit,
    watch,
    clearErrors,
    formState: { errors },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    mode: 'onBlur',
    defaultValues: {
      identityType: 'NID',
      identityNumber: '',
    },
  });

  const selectedIdentityType = watch('identityType');

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    setIsSubmitting(true);

    try {
      const response = await authService.initiateLogin({
        identity_type: values.identityType,
        identity_number: sanitizeIdentityNumber(values.identityNumber),
      });

      router.push({
        pathname: '/login-otp',
        params: {
          loginReference: response.login_reference,
          maskedPhone: response.masked_phone,
          cooldown: String(response.resend_cooldown),
        },
      });
    } catch (err) {
      if (err instanceof AuthServiceError) {
        setServerError(err.message);
      } else {
        setServerError('Unable to initiate login right now. Please try again.');
      }
    } finally {
      setIsSubmitting(false);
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
          <View style={styles.badgePill}>
            <Ionicons name="key-outline" size={15} color={COLORS.chocopie} />
            <Text style={styles.badgeText}>PASSWORDLESS LOGIN</Text>
          </View>
          <Text style={styles.heading}>Secure Citizen Login</Text>
          <Text style={styles.subtitle}>
            Sign in using your National ID or Birth Certificate number. We will send a
            one-time code to your registered phone.
          </Text>
        </View>

        <ErrorMessage message={serverError} />

        <View style={styles.formCard}>
          <Controller
            control={control}
            name="identityType"
            render={({ field: { value, onChange } }) => (
              <IdentityTypeSelector
                value={value}
                onChange={(next) => {
                  onChange(next);
                  clearErrors('identityNumber');
                  setServerError(null);
                }}
                error={errors.identityType?.message}
              />
            )}
          />

          <Controller
            control={control}
            name="identityNumber"
            render={({ field: { value, onChange, onBlur } }) => (
              <IdentityNumberInput
                identityType={selectedIdentityType}
                value={value}
                onChangeText={(txt) => {
                  onChange(txt);
                  if (serverError) {
                    setServerError(null);
                  }
                }}
                onBlur={onBlur}
                error={errors.identityNumber?.message}
              />
            )}
          />
        </View>

        {isSubmitting ? <LoadingIndicator message="Checking citizen eligibility..." /> : null}

        <PrimaryButton
          label="Continue"
          loading={isSubmitting}
          onPress={handleSubmit(onSubmit)}
        />

        <Pressable onPress={() => router.push('/register')} style={styles.createLink}>
          <Text style={styles.createLinkText}>
            New to Civinity? <Text style={styles.createLinkBold}>Create Account</Text>
          </Text>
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
  badgePill: {
    alignSelf: 'flex-start',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: COLORS.lavender,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: RADII.pill,
    borderWidth: 1.5,
    borderColor: COLORS.chocopie,
  },
  badgeText: {
    fontFamily: FONTS.subheadingOswald,
    fontSize: 11.5,
    letterSpacing: 0.7,
    color: COLORS.chocopie,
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
  formCard: {
    backgroundColor: COLORS.surface,
    borderRadius: RADII.lg,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    padding: SPACING.md,
    gap: SPACING.md,
  },
  createLink: {
    alignItems: 'center',
    paddingVertical: SPACING.xs,
  },
  createLinkText: {
    fontFamily: FONTS.body,
    fontSize: 14,
    color: COLORS.chocopie,
  },
  createLinkBold: {
    fontFamily: FONTS.bodySemiBold,
    textDecorationLine: 'underline',
  },
});
