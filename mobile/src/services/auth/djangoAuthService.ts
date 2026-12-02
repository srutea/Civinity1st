import axios, { AxiosError } from 'axios';

import { apiClient } from '../../api/client';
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
import { AuthServiceError, IAuthService } from './authService.interface';

interface DjangoErrorPayload {
  code?: AuthErrorCode;
  detail?: string;
  message?: string;
  field?: string;
}

function mapAxiosError(err: unknown): AuthServiceError {
  if (axios.isAxiosError(err)) {
    const axiosErr = err as AxiosError<DjangoErrorPayload>;
    if (!axiosErr.response) {
      return new AuthServiceError(
        'NETWORK_ERROR',
        'Unable to reach Civinity servers. Check your Wi-Fi or server connection and try again.'
      );
    }

    const { status, data } = axiosErr.response;
    const code = data?.code;
    const message = data?.message || data?.detail;

    if (status >= 500) {
      return new AuthServiceError(
        'SERVER_UNAVAILABLE',
        'Civinity verification service is temporarily unavailable. Please try again shortly.'
      );
    }

    if (code) {
      return new AuthServiceError(
        code,
        message || 'Request could not be completed.',
        data?.field
      );
    }

    if (status === 429) {
      return new AuthServiceError(
        'TOO_MANY_ATTEMPTS',
        'Too many attempts. Please wait before trying again.'
      );
    }

    if (status === 401) {
      return new AuthServiceError(
        'INVALID_TOKEN',
        'Your session has expired. Please sign in again.'
      );
    }

    return new AuthServiceError(
      'UNKNOWN_ERROR',
      message || 'An unexpected error occurred. Please try again.'
    );
  }

  return new AuthServiceError(
    'UNKNOWN_ERROR',
    err instanceof Error ? err.message : 'An unexpected error occurred.'
  );
}

/**
 * Production Django REST Framework auth adapter aligned with /api/auth/ endpoints.
 */
export const djangoAuthService: IAuthService = {
  async register(payload: RegisterRequest): Promise<RegisterResponse> {
    try {
      const { data } = await apiClient.post<RegisterResponse>('/auth/register/', payload);
      return data;
    } catch (err) {
      throw mapAxiosError(err);
    }
  },

  async sendRegistrationOtp(registrationId: string): Promise<ResendOtpResponse> {
    try {
      const { data } = await apiClient.post<ResendOtpResponse>(
        '/auth/registration/send-otp/',
        { registration_id: registrationId }
      );
      return data;
    } catch (err) {
      throw mapAxiosError(err);
    }
  },

  async verifyRegistrationOtp(
    payload: VerifyRegistrationOtpRequest
  ): Promise<VerifyRegistrationOtpResponse> {
    try {
      const { data } = await apiClient.post<VerifyRegistrationOtpResponse>(
        '/auth/registration/verify-otp/',
        payload
      );
      return data;
    } catch (err) {
      throw mapAxiosError(err);
    }
  },

  async updateRegistrationPhone(
    payload: UpdateRegistrationPhoneRequest
  ): Promise<UpdateRegistrationPhoneResponse> {
    try {
      const { data } = await apiClient.patch<UpdateRegistrationPhoneResponse>(
        '/auth/registration/update-phone/',
        payload
      );
      return data;
    } catch (err) {
      throw mapAxiosError(err);
    }
  },

  async initiateLogin(payload: InitiateLoginRequest): Promise<InitiateLoginResponse> {
    try {
      const { data } = await apiClient.post<InitiateLoginResponse>('/auth/login/', payload);
      return data;
    } catch (err) {
      throw mapAxiosError(err);
    }
  },

  async verifyLoginOtp(payload: VerifyLoginOtpRequest): Promise<VerifyLoginOtpResponse> {
    try {
      const { data } = await apiClient.post<VerifyLoginOtpResponse>(
        '/auth/login/verify-otp/',
        payload
      );
      return data;
    } catch (err) {
      throw mapAxiosError(err);
    }
  },

  async resendOtp(reference: string): Promise<ResendOtpResponse> {
    try {
      const { data } = await apiClient.post<ResendOtpResponse>('/auth/resend-otp/', {
        reference,
      });
      return data;
    } catch (err) {
      throw mapAxiosError(err);
    }
  },

  async getRegistrationStatus(registrationId?: string): Promise<RegistrationStatusResponse> {
    try {
      const query = registrationId
        ? `?registration_id=${encodeURIComponent(registrationId)}`
        : '';
      const { data } = await apiClient.get<RegistrationStatusResponse>(
        `/auth/registration-status/${query}`
      );
      return data;
    } catch (err) {
      throw mapAxiosError(err);
    }
  },

  async getMe(): Promise<CitizenUser> {
    try {
      const { data } = await apiClient.get<{ success: boolean; user: CitizenUser }>(
        '/auth/profile/'
      );
      return data.user;
    } catch (err) {
      throw mapAxiosError(err);
    }
  },

  async updateProfile(payload: {
    full_name?: string;
    profession?: string;
    institution_name?: string;
  }): Promise<CitizenUser> {
    try {
      const { data } = await apiClient.put<{ success: boolean; user: CitizenUser }>(
        '/auth/profile/update/',
        payload
      );
      return data.user;
    } catch (err) {
      throw mapAxiosError(err);
    }
  },

  async logout(refreshToken: string): Promise<void> {
    try {
      await apiClient.post('/auth/logout/', { refresh: refreshToken });
    } catch (err) {
      throw mapAxiosError(err);
    }
  },
};
