import { IAuthService } from './authService.interface';
import { djangoAuthService } from './djangoAuthService';
import { mockAuthService } from './mockAuthService';

/**
 * Connected to live Django REST Framework by default.
 * Set EXPO_PUBLIC_USE_MOCK_AUTH=true only for isolated offline UI testing.
 */
export const IS_MOCK_AUTH = process.env.EXPO_PUBLIC_USE_MOCK_AUTH === 'true';

export const authService: IAuthService = IS_MOCK_AUTH
  ? mockAuthService
  : djangoAuthService;

export { AuthServiceError } from './authService.interface';
export type { IAuthService } from './authService.interface';
export { tokenStorage } from './tokenStorage';
