import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import Constants from 'expo-constants';
import { Platform } from 'react-native';

import { AuthTokens } from '../types/auth';

function resolveBackendOrigin(): string {
  const envUrl =
    process.env.EXPO_PUBLIC_API_URL?.trim() ||
    process.env.EXPO_PUBLIC_API_BASE_URL?.trim();
  if (envUrl) {
    return envUrl.replace(/\/api(\/v1)?\/?$/, '').replace(/\/+$/, '');
  }

  // Derive LAN host IP dynamically from Expo dev server for physical Android testing.
  const hostUri = Constants.expoConfig?.hostUri;
  if (hostUri) {
    const host = hostUri.split(':')[0];
    if (host && host !== 'localhost' && host !== '127.0.0.1') {
      return `http://${host}:8000`;
    }
  }

  if (Platform.OS === 'android') {
    return 'http://10.0.2.2:8000';
  }

  return 'http://127.0.0.1:8000';
}

export const API_ORIGIN = resolveBackendOrigin();
export const API_BASE_URL = `${API_ORIGIN}/api`;

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

interface TokenBridge {
  getAccessToken: () => string | null;
  getRefreshToken: () => string | null;
  onTokensRefreshed: (tokens: AuthTokens) => Promise<void>;
  onAuthFailure: () => Promise<void>;
}

let tokenBridge: TokenBridge | null = null;
let refreshPromise: Promise<string | null> | null = null;

export function registerApiTokenBridge(bridge: TokenBridge): void {
  tokenBridge = bridge;
}

const SKIP_AUTH_PATHS = [
  '/auth/register/',
  '/auth/registration/',
  '/auth/login/',
  '/auth/resend-otp/',
  '/auth/token/refresh/',
  '/auth/registration-status/',
];

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const url = config.url ?? '';
  const shouldSkip = SKIP_AUTH_PATHS.some((path) => url.startsWith(path));
  const accessToken = tokenBridge?.getAccessToken();

  if (!shouldSkip && accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as
      | (InternalAxiosRequestConfig & { _retry?: boolean })
      | undefined;

    if (
      !originalRequest ||
      error.response?.status !== 401 ||
      originalRequest._retry ||
      !tokenBridge
    ) {
      return Promise.reject(error);
    }

    const url = originalRequest.url ?? '';
    if (SKIP_AUTH_PATHS.some((path) => url.startsWith(path))) {
      return Promise.reject(error);
    }

    const refreshToken = tokenBridge.getRefreshToken();
    if (!refreshToken) {
      await tokenBridge.onAuthFailure();
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    try {
      if (!refreshPromise) {
        refreshPromise = (async () => {
          try {
            const { data } = await axios.post<{ access: string; refresh?: string }>(
              `${API_BASE_URL}/auth/token/refresh/`,
              { refresh: refreshToken },
              { timeout: 10000 }
            );
            const nextTokens: AuthTokens = {
              access: data.access,
              refresh: data.refresh ?? refreshToken,
            };
            await tokenBridge?.onTokensRefreshed(nextTokens);
            return nextTokens.access;
          } catch {
            await tokenBridge?.onAuthFailure();
            return null;
          } finally {
            refreshPromise = null;
          }
        })();
      }

      const nextAccess = await refreshPromise;
      if (!nextAccess) {
        return Promise.reject(error);
      }

      originalRequest.headers.Authorization = `Bearer ${nextAccess}`;
      return apiClient(originalRequest);
    } catch (refreshErr) {
      return Promise.reject(refreshErr);
    }
  }
);

export interface HealthResponse {
  service: string;
  status: string;
  version: string;
  database: {
    status: string;
    engine: string;
    postgis_extension: boolean;
    geodjango_enabled: boolean;
    detail?: string;
  };
  ai_provider: {
    name: string;
    configured: boolean;
  };
  realtime: {
    channels_enabled: boolean;
    ws_health_path: string;
  };
}

export async function fetchBackendHealth(): Promise<HealthResponse> {
  const response = await apiClient.get<HealthResponse>('/v1/health/');
  return response.data;
}
