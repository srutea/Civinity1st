import {
  CitizenUser,
  IdentityType,
  IdentityVerificationStatus,
  InitiateLoginRequest,
  InitiateLoginResponse,
  RegisterRequest,
  RegisterResponse,
  RegistrationStatusResponse,
  ResendOtpResponse,
  UpdateRegistrationPhoneRequest,
  UpdateRegistrationPhoneResponse,
  VerifyLoginOtpRequest,
  VerifyLoginOtpResponse,
  VerifyRegistrationOtpRequest,
  VerifyRegistrationOtpResponse,
} from '../../types/auth';
import { maskPhoneNumber } from '../../utils/phone';
import { maskIdentityNumber, sanitizeIdentityNumber } from '../../utils/validation';
import { AuthServiceError, IAuthService } from './authService.interface';

interface MockRecord {
  registrationId: string;
  user: CitizenUser;
  identityNumber: string;
  phoneNumber: string;
  phoneVerified: boolean;
}

const mockRecords = new Map<string, MockRecord>([
  [
    'NID:1234567890',
    {
      registrationId: 'reg-seed-verified',
      identityNumber: '1234567890',
      phoneNumber: '+8801712345678',
      phoneVerified: true,
      user: {
        id: 1,
        full_name: 'Amina Rahman',
        identity_type: 'NID',
        identity_masked: '******7890',
        masked_phone: '******5678',
        profession: 'Teacher',
        verification_status: 'VERIFIED',
        account_status: 'ACTIVE',
      },
    },
  ],
]);

const loginSessions = new Map<string, MockRecord>();
const delay = (ms = 400) => new Promise((resolve) => setTimeout(resolve, ms));

function recordKey(identityType: IdentityType, identityNumber: string): string {
  return `${identityType}:${sanitizeIdentityNumber(identityNumber)}`;
}

export const mockAuthService: IAuthService = {
  async register(payload: RegisterRequest): Promise<RegisterResponse> {
    await delay();
    const cleanedId = sanitizeIdentityNumber(payload.identity_number);
    const key = recordKey(payload.identity_type, cleanedId);

    if (mockRecords.has(key)) {
      throw new AuthServiceError(
        'DUPLICATE_IDENTITY',
        'An account with this identity number is already registered.',
        'identityNumber'
      );
    }

    const registrationId = `reg-${Date.now()}`;
    const maskedIdentity = maskIdentityNumber(cleanedId);
    const maskedPhone = maskPhoneNumber(payload.phone_number);

    mockRecords.set(key, {
      registrationId,
      identityNumber: cleanedId,
      phoneNumber: payload.phone_number,
      phoneVerified: false,
      user: {
        id: Date.now(),
        full_name: payload.full_name.trim(),
        identity_type: payload.identity_type,
        identity_masked: maskedIdentity,
        masked_phone: maskedPhone,
        profession: payload.profession,
        institution_name: payload.institution_name?.trim() || undefined,
        verification_status: 'PENDING',
        account_status: 'PENDING',
      },
    });

    return {
      success: true,
      message: 'Registration initiated',
      registration_id: registrationId,
      verification_required: true,
      identity_type: payload.identity_type,
      identity_masked: maskedIdentity,
      masked_phone: maskedPhone,
      otp_expires_in: 300,
      resend_cooldown: 60,
    };
  },

  async sendRegistrationOtp(registrationId: string): Promise<ResendOtpResponse> {
    await delay();
    return {
      success: true,
      message: 'OTP sent',
      reference: registrationId,
      masked_phone: '******0000',
      otp_expires_in: 300,
      resend_cooldown: 60,
    };
  },

  async verifyRegistrationOtp(
    payload: VerifyRegistrationOtpRequest
  ): Promise<VerifyRegistrationOtpResponse> {
    await delay();
    if (payload.otp !== '123456') {
      throw new AuthServiceError('INVALID_OTP', 'Invalid OTP code.');
    }
    const record = Array.from(mockRecords.values()).find(
      (r) => r.registrationId === payload.registration_id
    );
    if (record) {
      record.phoneVerified = true;
    }
    const status: IdentityVerificationStatus = record?.user.verification_status ?? 'PENDING';
    return {
      success: true,
      message: 'Phone verified.',
      phone_verified: true,
      identity_verification_status: status,
      account_status: status === 'VERIFIED' ? 'ACTIVE' : 'PENDING',
    };
  },

  async updateRegistrationPhone(
    payload: UpdateRegistrationPhoneRequest
  ): Promise<UpdateRegistrationPhoneResponse> {
    await delay();
    const masked = maskPhoneNumber(payload.phone_number);
    return {
      success: true,
      message: 'Phone updated.',
      masked_phone: masked,
      otp_expires_in: 300,
      resend_cooldown: 60,
    };
  },

  async initiateLogin(payload: InitiateLoginRequest): Promise<InitiateLoginResponse> {
    await delay();
    const cleanedId = sanitizeIdentityNumber(payload.identity_number);
    const record = mockRecords.get(recordKey(payload.identity_type, cleanedId));
    if (!record) {
      throw new AuthServiceError(
        'ACCOUNT_NOT_FOUND',
        'No eligible citizen account matched those identity details.'
      );
    }
    const loginRef = `login-${Date.now()}`;
    loginSessions.set(loginRef, record);
    return {
      success: true,
      message: 'If the account is eligible, a verification code will be sent.',
      login_reference: loginRef,
      masked_phone: record.user.masked_phone ?? '******',
      otp_expires_in: 300,
      resend_cooldown: 60,
    };
  },

  async verifyLoginOtp(payload: VerifyLoginOtpRequest): Promise<VerifyLoginOtpResponse> {
    await delay();
    if (payload.otp !== '123456') {
      throw new AuthServiceError('INVALID_OTP', 'Invalid OTP code.');
    }
    const record = loginSessions.get(payload.login_reference);
    if (!record) {
      throw new AuthServiceError('OTP_EXPIRED', 'Login session expired.');
    }
    return {
      success: true,
      message: 'Login successful',
      user: record.user,
      tokens: { access: 'mock-access', refresh: 'mock-refresh' },
    };
  },

  async resendOtp(reference: string): Promise<ResendOtpResponse> {
    await delay();
    return {
      success: true,
      message: 'OTP sent',
      reference,
      masked_phone: '******0000',
      otp_expires_in: 300,
      resend_cooldown: 60,
    };
  },

  async getRegistrationStatus(registrationId?: string): Promise<RegistrationStatusResponse> {
    await delay();
    const record = Array.from(mockRecords.values()).find(
      (r) => r.registrationId === registrationId
    );
    return {
      success: true,
      registration_id: registrationId ?? '',
      phone_verified: record?.phoneVerified ?? false,
      identity_verification_status: record?.user.verification_status ?? 'PENDING',
      account_status: record?.user.account_status ?? 'PENDING',
      identity_type: record?.user.identity_type ?? 'NID',
      identity_masked: record?.user.identity_masked ?? '******',
      updated_at: new Date().toISOString(),
    };
  },

  async getMe(): Promise<CitizenUser> {
    await delay();
    const first = Array.from(mockRecords.values())[0];
    return first.user;
  },

  async updateProfile(payload: {
    full_name?: string;
    profession?: string;
    institution_name?: string;
  }): Promise<CitizenUser> {
    await delay();
    const first = Array.from(mockRecords.values())[0];
    return {
      ...first.user,
      full_name: payload.full_name ?? first.user.full_name,
    };
  },

  async logout(): Promise<void> {
    await delay(200);
  },
};
