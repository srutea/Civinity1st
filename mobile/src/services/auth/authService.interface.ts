import {
  AuthErrorCode,
  CitizenUser,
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

export class AuthServiceError extends Error {
  readonly code: AuthErrorCode;
  readonly field?: string;

  constructor(code: AuthErrorCode, message: string, field?: string) {
    super(message);
    this.name = 'AuthServiceError';
    this.code = code;
    this.field = field;
  }
}

export interface IAuthService {
  register(payload: RegisterRequest): Promise<RegisterResponse>;
  sendRegistrationOtp(registrationId: string): Promise<ResendOtpResponse>;
  verifyRegistrationOtp(
    payload: VerifyRegistrationOtpRequest
  ): Promise<VerifyRegistrationOtpResponse>;
  updateRegistrationPhone(
    payload: UpdateRegistrationPhoneRequest
  ): Promise<UpdateRegistrationPhoneResponse>;
  initiateLogin(payload: InitiateLoginRequest): Promise<InitiateLoginResponse>;
  verifyLoginOtp(payload: VerifyLoginOtpRequest): Promise<VerifyLoginOtpResponse>;
  resendOtp(reference: string): Promise<ResendOtpResponse>;
  getRegistrationStatus(registrationId?: string): Promise<RegistrationStatusResponse>;
  getMe(): Promise<CitizenUser>;
  updateProfile(payload: {
    full_name?: string;
    profession?: string;
    institution_name?: string;
  }): Promise<CitizenUser>;
  logout(refreshToken: string): Promise<void>;
}
