export type IdentityType = 'NID' | 'BIRTH_CERTIFICATE';

export type Profession =
  | 'Student'
  | 'Teacher'
  | 'Government Employee'
  | 'Private Employee'
  | 'Business Owner'
  | 'Other';

export const PROFESSION_OPTIONS: Profession[] = [
  'Student',
  'Teacher',
  'Government Employee',
  'Private Employee',
  'Business Owner',
  'Other',
];

export type IdentityVerificationStatus = 'PENDING' | 'VERIFIED' | 'REJECTED';
export type AccountStatus = 'PENDING' | 'ACTIVE' | 'SUSPENDED';

export type AuthErrorCode =
  | 'DUPLICATE_IDENTITY'
  | 'DUPLICATE_PHONE'
  | 'INVALID_OTP'
  | 'OTP_EXPIRED'
  | 'RESEND_COOLDOWN'
  | 'RESEND_LIMIT_EXCEEDED'
  | 'ACCOUNT_NOT_FOUND'
  | 'IDENTITY_NOT_VERIFIED'
  | 'ACCOUNT_PENDING'
  | 'ACCOUNT_REJECTED'
  | 'ACCOUNT_SUSPENDED'
  | 'ACCOUNT_NOT_ACTIVE'
  | 'ACCOUNT_NOT_ELIGIBLE'
  | 'TOO_MANY_ATTEMPTS'
  | 'INVALID_TOKEN'
  | 'NETWORK_ERROR'
  | 'SERVER_UNAVAILABLE'
  | 'VALIDATION_ERROR'
  | 'NOT_FOUND'
  | 'UNKNOWN_ERROR';

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface CitizenUser {
  id: number;
  full_name: string;
  profession: Profession;
  institution_name?: string;
  identity_type: IdentityType;
  identity_masked: string;
  masked_phone?: string;
  phone_verified?: boolean;
  verification_status: IdentityVerificationStatus;
  account_status?: AccountStatus;
}

export interface RegisterRequest {
  full_name: string;
  identity_type: IdentityType;
  identity_number: string;
  phone_number: string;
  profession: Profession;
  institution_name?: string;
}

export interface RegisterResponse {
  success: boolean;
  message: string;
  registration_id: string;
  verification_required: boolean;
  identity_type: IdentityType;
  identity_masked: string;
  masked_phone: string;
  otp_expires_in: number;
  resend_cooldown: number;
}

export interface VerifyRegistrationOtpRequest {
  registration_id: string;
  otp: string;
}

export interface VerifyRegistrationOtpResponse {
  success: boolean;
  message: string;
  phone_verified: boolean;
  identity_verification_status: IdentityVerificationStatus;
  account_status: AccountStatus;
}

export interface UpdateRegistrationPhoneRequest {
  registration_id: string;
  phone_number: string;
}

export interface UpdateRegistrationPhoneResponse {
  success: boolean;
  message: string;
  masked_phone: string;
  otp_expires_in: number;
  resend_cooldown: number;
}

export interface InitiateLoginRequest {
  identity_type: IdentityType;
  identity_number: string;
}

export interface InitiateLoginResponse {
  success: boolean;
  message: string;
  login_reference: string;
  masked_phone: string;
  otp_expires_in: number;
  resend_cooldown: number;
}

export interface VerifyLoginOtpRequest {
  login_reference: string;
  otp: string;
}

export interface VerifyLoginOtpResponse {
  success: boolean;
  message: string;
  user: CitizenUser;
  tokens: AuthTokens;
}

export interface ResendOtpResponse {
  success: boolean;
  message: string;
  reference: string;
  masked_phone: string;
  otp_expires_in: number;
  resend_cooldown: number;
}

export interface RegistrationStatusResponse {
  success: boolean;
  registration_id: string;
  phone_verified: boolean;
  identity_verification_status: IdentityVerificationStatus;
  account_status: AccountStatus;
  identity_type: IdentityType;
  identity_masked: string;
  rejection_reason?: string;
  updated_at: string;
}
