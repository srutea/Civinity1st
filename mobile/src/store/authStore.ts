import { create } from 'zustand';

import { registerApiTokenBridge } from '../api/client';
import { authService, tokenStorage } from '../services/auth';
import { AuthTokens, CitizenUser } from '../types/auth';

type AuthLifecycleStatus =
  | 'idle'
  | 'hydrating'
  | 'authenticated'
  | 'unauthenticated';

interface AuthState {
  isAuthenticated: boolean;
  user: CitizenUser | null;
  accessToken: string | null;
  refreshToken: string | null;
  isLoading: boolean;
  isHydrated: boolean;
  authStatus: AuthLifecycleStatus;
  pendingRegistrationId: string | null;
  hydrate: () => Promise<void>;
  setSession: (tokens: AuthTokens, user: CitizenUser) => Promise<void>;
  setPendingRegistrationId: (registrationId: string | null) => Promise<void>;
  refreshUser: () => Promise<void>;
  signOut: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  isAuthenticated: false,
  user: null,
  accessToken: null,
  refreshToken: null,
  isLoading: false,
  isHydrated: false,
  authStatus: 'idle',
  pendingRegistrationId: null,

  hydrate: async () => {
    set({ isLoading: true, authStatus: 'hydrating' });
    const [saved, pendingRegId] = await Promise.all([
      tokenStorage.loadSession(),
      tokenStorage.getPendingRegistrationId(),
    ]);

    if (!saved) {
      set({
        isAuthenticated: false,
        user: null,
        accessToken: null,
        refreshToken: null,
        pendingRegistrationId: pendingRegId,
        isLoading: false,
        isHydrated: true,
        authStatus: 'unauthenticated',
      });
      return;
    }

    set({
      isAuthenticated: true,
      user: saved.user,
      accessToken: saved.tokens.access,
      refreshToken: saved.tokens.refresh,
      pendingRegistrationId: pendingRegId,
    });

    try {
      // Validate stored access token (Axios interceptor auto-refreshes if expired)
      const freshUser = await authService.getMe();
      const latestAccess = get().accessToken ?? saved.tokens.access;
      const latestRefresh = get().refreshToken ?? saved.tokens.refresh;
      await tokenStorage.saveSession(
        { access: latestAccess, refresh: latestRefresh },
        freshUser
      );
      set({
        isAuthenticated: true,
        user: freshUser,
        isLoading: false,
        isHydrated: true,
        authStatus: 'authenticated',
      });
    } catch {
      await tokenStorage.clearSession();
      set({
        isAuthenticated: false,
        user: null,
        accessToken: null,
        refreshToken: null,
        isLoading: false,
        isHydrated: true,
        authStatus: 'unauthenticated',
      });
    }
  },

  setSession: async (tokens, user) => {
    await tokenStorage.saveSession(tokens, user);
    await tokenStorage.clearPendingRegistrationId();
    set({
      isAuthenticated: true,
      user,
      accessToken: tokens.access,
      refreshToken: tokens.refresh,
      pendingRegistrationId: null,
      authStatus: 'authenticated',
    });
  },

  setPendingRegistrationId: async (registrationId) => {
    if (registrationId) {
      await tokenStorage.savePendingRegistrationId(registrationId);
    } else {
      await tokenStorage.clearPendingRegistrationId();
    }
    set({ pendingRegistrationId: registrationId });
  },

  refreshUser: async () => {
    const freshUser = await authService.getMe();
    const { accessToken, refreshToken } = get();
    if (accessToken && refreshToken) {
      await tokenStorage.saveSession(
        { access: accessToken, refresh: refreshToken },
        freshUser
      );
    }
    set({ user: freshUser });
  },

  signOut: async () => {
    set({ isLoading: true });
    const refresh = get().refreshToken;
    if (refresh) {
      try {
        await authService.logout(refresh);
      } catch {
        // Proceed with local token cleanup even if server logout fails
      }
    }
    await tokenStorage.clearSession();
    set({
      isAuthenticated: false,
      user: null,
      accessToken: null,
      refreshToken: null,
      isLoading: false,
      authStatus: 'unauthenticated',
    });
  },
}));

registerApiTokenBridge({
  getAccessToken: () => useAuthStore.getState().accessToken,
  getRefreshToken: () => useAuthStore.getState().refreshToken,
  onTokensRefreshed: async (tokens) => {
    await tokenStorage.saveTokens(tokens);
    useAuthStore.setState({
      accessToken: tokens.access,
      refreshToken: tokens.refresh,
    });
  },
  onAuthFailure: async () => {
    await tokenStorage.clearSession();
    useAuthStore.setState({
      isAuthenticated: false,
      user: null,
      accessToken: null,
      refreshToken: null,
      authStatus: 'unauthenticated',
    });
  },
});
