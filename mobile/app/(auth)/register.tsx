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
import { PhoneNumberInput } from '../../src/components/auth/PhoneNumberInput';
import { ProfessionPicker } from '../../src/components/auth/ProfessionPicker';
import { TermsCheckbox } from '../../src/components/auth/TermsCheckbox';
import { ErrorMessage } from '../../src/components/common/ErrorMessage';
import { FormInput } from '../../src/components/common/FormInput';
import { LoadingIndicator } from '../../src/components/common/LoadingIndicator';
import { PrimaryButton } from '../../src/components/common/PrimaryButton';
import { COLORS, FONTS, RADII, SPACING } from '../../src/constants/theme';
import { AuthServiceError, authService } from '../../src/services/auth';
import { useAuthStore } from '../../src/store/authStore';
import { normalizeBangladeshPhoneToE164 } from '../../src/utils/phone';
import {
  RegistrationFormValues,
  registrationSchema,
  sanitizeIdentityNumber,
} from '../../src/utils/validation';

export default function RegisterScreen() {
  const router = useRouter();
  const setPendingRegistrationId = useAuthStore((s) => s.setPendingRegistrationId);
  const [serverError, setServerError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const {
    control,
    handleSubmit,
    watch,
    setError,
    clearErrors,
    formState: { errors },
  } = useForm<RegistrationFormValues>({
    resolver: zodResolver(registrationSchema),
    mode: 'onBlur',
    defaultValues: {
      fullName: '',
      identityType: 'NID',
      identityNumber: '',
      phoneNumber: '',
      profession: 'Student',
      institutionName: '',
      termsAccepted: false,
    },
  });

  const selectedIdentityType = watch('identityType');
  const selectedProfession = watch('profession');

  const onSubmit = async (values: RegistrationFormValues) => {
    setServerError(null);
    const normalizedPhone = normalizeBangladeshPhoneToE164(values.phoneNumber);
    if (!normalizedPhone) {
      setError('phoneNumber', {
        message: 'Enter a valid Bangladesh phone number (01XXXXXXXXX or +8801XXXXXXXXX).',
      });
      return;
    }

    if (values.profession === 'Student' && !values.institutionName?.trim()) {
      setError('institutionName', {
        message: 'Please enter your school or college name.',
      });
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await authService.register({
        full_name: values.fullName.trim(),
        identity_type: values.identityType,
        identity_number: sanitizeIdentityNumber(values.identityNumber),
        phone_number: normalizedPhone,
        profession: values.profession,
        institution_name:
          values.profession === 'Student' ? values.institutionName?.trim() : undefined,
      });

      await setPendingRegistrationId(response.registration_id);

      if (response.verification_required) {
        router.push({
          pathname: '/verify-identity',
          params: {
            registrationId: response.registration_id,
            identityType: response.identity_type,
            identityMasked: response.identity_masked,
            maskedPhone: response.masked_phone,
            cooldown: String(response.resend_cooldown),
          },
        });
        return;
      }

      router.replace({
        pathname: '/registration-status',
        params: {
          registrationId: response.registration_id,
          phoneVerified: 'false',
        },
      });
    } catch (err) {
      if (err instanceof AuthServiceError) {
        if (err.code === 'DUPLICATE_IDENTITY') {
          setError('identityNumber', { message: err.message });
        } else if (err.code === 'DUPLICATE_PHONE') {
          setError('phoneNumber', { message: err.message });
        }
        setServerError(err.message);
      } else {
        setServerError('Registration failed. Please check your details and try again.');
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
          <Text style={styles.title}>Create Citizen Account</Text>
          <Text style={styles.subtitle}>
            Your identity information protects Civinity communities from fake reports.
          </Text>
        </View>

        <ErrorMessage message={serverError} />

        <View style={styles.formCard}>
          <Controller
            control={control}
            name="fullName"
            render={({ field: { value, onChange, onBlur } }) => (
              <FormInput
                label="Full Name"
                required
                value={value}
                onChangeText={onChange}
                onBlur={onBlur}
                placeholder="Enter your full legal name"
                autoCapitalize="words"
                maxLength={100}
                error={errors.fullName?.message}
                leftAddon={
                  <Ionicons name="person-outline" size={20} color={COLORS.chocopie} />
                }
              />
            )}
          />

          <Controller
            control={control}
            name="identityType"
            render={({ field: { value, onChange } }) => (
              <IdentityTypeSelector
                value={value}
                onChange={(nextType) => {
                  onChange(nextType);
                  clearErrors('identityNumber');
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
                onChangeText={onChange}
                onBlur={onBlur}
                error={errors.identityNumber?.message}
              />
            )}
          />

          <Controller
            control={control}
            name="phoneNumber"
            render={({ field: { value, onChange, onBlur } }) => (
              <PhoneNumberInput
                value={value}
                onChangeText={onChange}
                onBlur={onBlur}
                error={errors.phoneNumber?.message}
              />
            )}
          />

          <Controller
            control={control}
            name="profession"
            render={({ field: { value, onChange } }) => (
              <ProfessionPicker
                value={value}
                onChange={onChange}
                error={errors.profession?.message}
              />
            )}
          />

          {selectedProfession === 'Student' ? (
            <Controller
              control={control}
              name="institutionName"
              render={({ field: { value, onChange, onBlur } }) => (
                <FormInput
                  label="School / College"
                  required
                  value={value ?? ''}
                  onChangeText={onChange}
                  onBlur={onBlur}
                  placeholder="e.g. Dhaka College / Viqarunnisa Noon School"
                  autoCapitalize="words"
                  maxLength={120}
                  error={errors.institutionName?.message}
                  leftAddon={
                    <Ionicons name="school-outline" size={20} color={COLORS.chocopie} />
                  }
                />
              )}
            />
          ) : null}

          <Controller
            control={control}
            name="termsAccepted"
            render={({ field: { value, onChange } }) => (
              <TermsCheckbox
                checked={value}
                onToggle={onChange}
                error={errors.termsAccepted?.message}
              />
            )}
          />
        </View>

        {isSubmitting ? (
          <LoadingIndicator message="Submitting citizen registration..." />
        ) : null}

        <PrimaryButton
          label="Create Account"
          loading={isSubmitting}
          onPress={handleSubmit(onSubmit)}
        />

        <Pressable onPress={() => router.replace('/login')} style={styles.footerLink}>
          <Text style={styles.footerText}>
            Already registered? <Text style={styles.footerBold}>Secure Login</Text>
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
    gap: 4,
  },
  title: {
    fontFamily: FONTS.headingOswald,
    fontSize: 22,
    color: COLORS.chocopie,
  },
  subtitle: {
    fontFamily: FONTS.body,
    fontSize: 13.5,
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
  footerLink: {
    alignItems: 'center',
    paddingVertical: SPACING.xs,
  },
  footerText: {
    fontFamily: FONTS.body,
    fontSize: 14,
    color: COLORS.chocopie,
  },
  footerBold: {
    fontFamily: FONTS.bodySemiBold,
    textDecorationLine: 'underline',
  },
});
