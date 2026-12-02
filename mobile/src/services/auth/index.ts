import { Platform } from 'react-native';

import { IAuthService } from './authService.interface';
import { djangoAuthService } from './djangoAuthService';
import { mockAuthService } from './mockAuthService';

const isGitHubPagesStaticHost =
  Platform.OS === 'web' &&
  typeof window !== 'undefined' &&
  window.location.hostname.endsWith('github.io') &&
  !process.env.EXPO_PUBLIC_API_URL &&
  !process.env.EXPO_PUBLIC_API_BASE_URL;

/**
 * Connected to live Django REST Framework by default.
 * Automatically uses mockAuthService on static github.io previews when no public API URL is set.
 */
export const IS_MOCK_AUTH =
  process.env.EXPO_PUBLIC_USE_MOCK_AUTH === 'true' || isGitHubPagesStaticHost;

export const authService: IAuthService = IS_MOCK_AUTH
  ? mockAuthService
  : djangoAuthService;

export { AuthServiceError } from './authService.interface';
export type { IAuthService } from './authService.interface';
export { tokenStorage } from './tokenStorage';
