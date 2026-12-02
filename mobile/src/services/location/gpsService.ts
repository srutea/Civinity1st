import * as Location from 'expo-location';

export interface ForegroundGPSFix {
  latitude: number;
  longitude: number;
  accuracyMeters: number;
  capturedAt: number;
}

export type GPSCaptureResult =
  | { ok: true; coords: ForegroundGPSFix }
  | { ok: false; code: 'PERMISSION_DENIED' | 'UNAVAILABLE'; message: string };

/**
 * Capture a single on-demand foreground GPS fix.
 * Never starts background location tracking and keeps location permission optional.
 */
export async function captureForegroundLocation(): Promise<GPSCaptureResult> {
  try {
    const { status } = await Location.requestForegroundPermissionsAsync();
    if (status !== Location.PermissionStatus.GRANTED) {
      return {
        ok: false,
        code: 'PERMISSION_DENIED',
        message:
          'Foreground location permission was declined. You can still explore news from any Bangladesh area manually.',
      };
    }

    const position = await Location.getCurrentPositionAsync({
      accuracy: Location.Accuracy.High,
    });

    return {
      ok: true,
      coords: {
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
        accuracyMeters: position.coords.accuracy ?? 50,
        capturedAt: position.timestamp,
      },
    };
  } catch (err) {
    return {
      ok: false,
      code: 'UNAVAILABLE',
      message:
        err instanceof Error
          ? err.message
          : 'Unable to obtain foreground GPS fix right now.',
    };
  }
}

export function formatDistanceLabel(distanceMeters: number | null): string | null {
  if (distanceMeters === null || Number.isNaN(distanceMeters)) {
    return null;
  }
  if (distanceMeters < 1000) {
    return `${Math.round(distanceMeters)} m away`;
  }
  return `${(distanceMeters / 1000).toFixed(1)} km away`;
}
