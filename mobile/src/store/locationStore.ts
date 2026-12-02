import { create } from 'zustand';

import {
  captureForegroundLocation,
  ForegroundGPSFix,
} from '../services/location/gpsService';
import { locationApiService } from '../services/location/locationApiService';
import { newsService } from '../services/news/newsService';
import { BangladeshArea } from '../types/news';
import { useAuthStore } from './authStore';

export type LocationMode = 'GPS' | 'MANUAL' | 'ALL_BD';

interface LocationState {
  mode: LocationMode;
  areaId: number | null;
  areaLabel: string;
  coords: ForegroundGPSFix | null;
  radiusKm: number | null;
  permissionStatus: 'GRANTED' | 'DENIED' | 'UNAVAILABLE' | 'UNKNOWN';
  isLocating: boolean;
  locationNotice: string | null;
  refreshLiveGPS: () => Promise<ForegroundGPSFix | null>;
  selectManualArea: (area: BangladeshArea) => void;
  selectAllBangladesh: () => void;
  setRadiusKm: (radiusKm: number | null) => void;
  clearNotice: () => void;
}

export const useLocationStore = create<LocationState>((set) => ({
  mode: 'ALL_BD',
  areaId: null,
  areaLabel: 'All Bangladesh',
  coords: null,
  radiusKm: null,
  permissionStatus: 'UNKNOWN',
  isLocating: false,
  locationNotice: null,

  refreshLiveGPS: async () => {
    set({ isLocating: true, locationNotice: null });
    const result = await captureForegroundLocation();
    const isAuthenticated = useAuthStore.getState().isAuthenticated;

    if (!result.ok) {
      const nextPerm =
        result.code === 'PERMISSION_DENIED' ? 'DENIED' : 'UNAVAILABLE';
      if (isAuthenticated) {
        locationApiService.savePermissionStatus(nextPerm).catch(() => {});
      }
      set({
        permissionStatus: nextPerm,
        isLocating: false,
        locationNotice: result.message,
      });
      return null;
    }

    let resolvedLabel = 'Live GPS Location';
    let resolvedAreaId: number | null = null;
    try {
      if (isAuthenticated) {
        await locationApiService.savePermissionStatus('GRANTED').catch(() => {});
        const updated = await locationApiService.updateLocation({
          latitude: result.coords.latitude,
          longitude: result.coords.longitude,
          accuracy_meters: result.coords.accuracyMeters,
          timestamp: result.coords.capturedAt,
        });
        if (updated.resolved_area) {
          resolvedLabel = `${updated.resolved_area.display_label} (Live GPS)`;
          resolvedAreaId = updated.resolved_area.id;
        }
      } else {
        const area = await newsService.resolveNearestArea(
          result.coords.latitude,
          result.coords.longitude
        );
        if (area) {
          resolvedLabel = `${area.display_label} (Live GPS)`;
          resolvedAreaId = area.id;
        }
      }
    } catch {
      // Non-blocking: discovery can still use ephemeral foreground coordinates
    }

    set({
      mode: 'GPS',
      permissionStatus: 'GRANTED',
      areaId: resolvedAreaId,
      areaLabel: resolvedLabel,
      coords: result.coords,
      radiusKm: 15,
      isLocating: false,
      locationNotice: null,
    });
    return result.coords;
  },

  selectManualArea: (area) =>
    set({
      mode: 'MANUAL',
      areaId: area.id,
      areaLabel: area.display_label,
      coords: {
        latitude: area.center_lat,
        longitude: area.center_lng,
        accuracyMeters: 0,
        capturedAt: Date.now(),
      },
      radiusKm: area.default_radius_km,
      locationNotice: null,
    }),

  selectAllBangladesh: () =>
    set({
      mode: 'ALL_BD',
      areaId: null,
      areaLabel: 'All Bangladesh',
      coords: null,
      radiusKm: null,
      locationNotice: null,
    }),

  setRadiusKm: (radiusKm) => set({ radiusKm }),
  clearNotice: () => set({ locationNotice: null }),
}));
