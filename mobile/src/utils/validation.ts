import { z } from 'zod';

import { IdentityType, PROFESSION_OPTIONS } from '../types/auth';
import { isValidBangladeshPhone, normalizeBangladeshPhoneToE164 } from './phone';

export interface IdentityValidationRule {
  label: string;
  minLength: number;
  maxLength: number;
  allowedLengths?: number[];
  pattern: RegExp;
  helperText: string;
  invalidMessage: string;
}

/**
 * Configurable identity number rules per document type.
 * Supports multiple valid NID formats (10, 13, 17 digits) and flexible Birth Certificate
 * formats without hardcoding a single length.
 */
export const IDENTITY_VALIDATION_RULES: Record<IdentityType, IdentityValidationRule> = {
  NID: {
    label: 'National ID (NID)',
    minLength: 10,
    maxLength: 17,
    allowedLengths: [10, 13, 17],
    pattern: /^[0-9]+$/,
    helperText: 'Enter your 10, 13, or 17-digit Smart/Old NID number.',
    invalidMessage: 'NID must be 10, 13, or 17 numeric digits (no spaces or symbols).',
  },
  BIRTH_CERTIFICATE: {
    label: 'Birth Certificate',
    minLength: 10,
    maxLength: 20,
    pattern: /^[A-Za-z0-9-]+$/,
    helperText: 'Enter your 17-digit or legacy Birth Registration number.',
    invalidMessage:
      'Birth Certificate number must be 10 to 20 characters (letters, digits, or hyphens).',
  },
};

export function sanitizeIdentityNumber(raw: string): string {
  return raw.trim();
}

export function validateIdentityNumberValue(
  identityType: IdentityType,
  rawNumber: string
): string | null {
  const trimmed = sanitizeIdentityNumber(rawNumber);
  const rule = IDENTITY_VALIDATION_RULES[identityType];

  if (!trimmed) {
    return `${rule.label} number is required.`;
  }

  if (trimmed.length < rule.minLength || trimmed.length > rule.maxLength) {
    return rule.invalidMessage;
  }

  if (rule.allowedLengths && !rule.allowedLengths.includes(trimmed.length)) {
    return rule.invalidMessage;
  }

  if (!rule.pattern.test(trimmed)) {
    return rule.invalidMessage;
  }

  return null;
}

export function maskIdentityNumber(rawNumber: string): string {
  const trimmed = sanitizeIdentityNumber(rawNumber);
  if (trimmed.length <= 4) {
    return '****';
  }
  const hiddenCount = trimmed.length - 4;
  return `${'*'.repeat(Math.min(hiddenCount, 8))}${trimmed.slice(-4)}`;
}

export const registrationSchema = z
  .object({
    fullName: z
      .string()
      .trim()
      .min(2, 'Full name must be at least 2 characters.')
      .max(100, 'Full name cannot exceed 100 characters.'),
    identityType: z.enum(['NID', 'BIRTH_CERTIFICATE']),
    identityNumber: z.string().transform(sanitizeIdentityNumber),
    phoneNumber: z
      .string()
      .trim()
      .refine(isValidBangladeshPhone, {
        message: 'Enter a valid Bangladesh mobile number (01XXXXXXXXX or +8801XXXXXXXXX).',
      })
      .transform((val) => normalizeBangladeshPhoneToE164(val) ?? val),
    profession: z.enum(PROFESSION_OPTIONS),
    institutionName: z
      .string()
      .trim()
      .max(120, 'Institution name cannot exceed 120 characters.')
      .optional(),
    termsAccepted: z.boolean().refine((val) => val === true, {
      message: 'You must accept the Terms & Conditions and Privacy Policy.',
    }),
  })
  .superRefine((data, ctx) => {
    const idError = validateIdentityNumberValue(data.identityType, data.identityNumber);
    if (idError) {
      ctx.addIssue({
        code: 'custom',
        path: ['identityNumber'],
        message: idError,
      });
    }
  });

export type RegistrationFormValues = z.input<typeof registrationSchema>;
export type RegistrationValidatedValues = z.output<typeof registrationSchema>;

export const loginSchema = z
  .object({
    identityType: z.enum(['NID', 'BIRTH_CERTIFICATE']),
    identityNumber: z.string().transform(sanitizeIdentityNumber),
  })
  .superRefine((data, ctx) => {
    const idError = validateIdentityNumberValue(data.identityType, data.identityNumber);
    if (idError) {
      ctx.addIssue({
        code: 'custom',
        path: ['identityNumber'],
        message: idError,
      });
    }
  });

export type LoginFormValues = z.input<typeof loginSchema>;
export type LoginValidatedValues = z.output<typeof loginSchema>;

export const phoneOnlySchema = z.object({
  phoneNumber: z
    .string()
    .trim()
    .refine(isValidBangladeshPhone, {
      message: 'Enter a valid Bangladesh number (01XXXXXXXXX or +8801XXXXXXXXX).',
    })
    .transform((val) => normalizeBangladeshPhoneToE164(val) ?? val),
});

export const otpSchema = z.object({
  otp: z
    .string()
    .trim()
    .regex(/^\d{6}$/, 'Enter the complete 6-digit OTP code.'),
});
