import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

import { AuthTokens, CitizenUser } from '../../types/auth';

const KEYS = {
  ACCESS_TOKEN: 'civinity_access_token',
  REFRESH_TOKEN: 'civinity_refresh_token',
  USER_PROFILE: 'civinity_user_profile',
  PENDING_REG_ID: 'civinity_pending_registration_id',
} as const;

async function setItem(key: string, value: string): Promise<void> {
  if (Platform.OS === 'web') {
    localStorage.setItem(key, value);
    return;
  }
  await SecureStore.setItemAsync(key, value);
}

async function getItem(key: string): Promise<string | null> {
  if (Platform.OS === 'web') {
    return localStorage.getItem(key);
  }
  return SecureStore.getItemAsync(key);
}

async function deleteItem(key: string): Promise<void> {
  if (Platform.OS === 'web') {
    localStorage.removeItem(key);
    return;
  }
  await SecureStore.deleteItemAsync(key);
}

export const tokenStorage = {
  async saveSession(tokens: AuthTokens, user: CitizenUser): Promise<void> {
    await Promise.all([
      setItem(KEYS.ACCESS_TOKEN, tokens.access),
      setItem(KEYS.REFRESH_TOKEN, tokens.refresh),
      setItem(KEYS.USER_PROFILE, JSON.stringify(user)),
    ]);
  },

  async saveTokens(tokens: AuthTokens): Promise<void> {
    await Promise.all([
      setItem(KEYS.ACCESS_TOKEN, tokens.access),
      setItem(KEYS.REFRESH_TOKEN, tokens.refresh),
    ]);
  },

  async savePendingRegistrationId(registrationId: string): Promise<void> {
    await setItem(KEYS.PENDING_REG_ID, registrationId);
  },

  async getPendingRegistrationId(): Promise<string | null> {
    return getItem(KEYS.PENDING_REG_ID);
  },

  async clearPendingRegistrationId(): Promise<void> {
    await deleteItem(KEYS.PENDING_REG_ID);
  },

  async loadSession(): Promise<{ tokens: AuthTokens; user: CitizenUser } | null> {
    const [access, refresh, rawUser] = await Promise.all([
      getItem(KEYS.ACCESS_TOKEN),
      getItem(KEYS.REFRESH_TOKEN),
      getItem(KEYS.USER_PROFILE),
    ]);

    if (!access || !refresh || !rawUser) {
      return null;
    }

    try {
      const user = JSON.parse(rawUser) as CitizenUser;
      return {
        tokens: { access, refresh },
        user,
      };
    } catch {
      return null;
    }
  },

  async clearSession(): Promise<void> {
    await Promise.all([
      deleteItem(KEYS.ACCESS_TOKEN),
      deleteItem(KEYS.REFRESH_TOKEN),
      deleteItem(KEYS.USER_PROFILE),
    ]);
  },
};
