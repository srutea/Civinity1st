import { apiClient } from '../../api/client';
import { BangladeshArea, NewsItemSummary } from '../../types/news';

export interface StoredLocationState {
  permission_status: 'GRANTED' | 'DENIED' | 'UNAVAILABLE' | 'UNKNOWN';
  resolved_area: BangladeshArea | null;
  accuracy_bucket: string;
  location_updated_at: string | null;
}

export interface LocationSettingsInfo {
  default_discovery_radius_km: number;
  verification_radius_meters: number;
  max_accuracy_meters: number;
  max_location_age_seconds: number;
  foreground_only: boolean;
  background_tracking_enabled: boolean;
  permission_guidance: string;
}

export const locationApiService = {
  async updateLocation(payload: {
    latitude: number;
    longitude: number;
    accuracy_meters: number;
    timestamp: number | string;
  }): Promise<StoredLocationState> {
    const { data } = await apiClient.post<{
      success: boolean;
      location: StoredLocationState;
    }>('/location/update/', payload);
    return data.location;
  },

  async getCurrentLocation(): Promise<StoredLocationState> {
    const { data } = await apiClient.get<{
      success: boolean;
      location: StoredLocationState;
    }>('/location/current/');
    return data.location;
  },

  async savePermissionStatus(
    status: 'GRANTED' | 'DENIED' | 'UNAVAILABLE'
  ): Promise<void> {
    await apiClient.post('/location/permission-status/', { status });
  },

  async getNearbyNews(lat: number, lng: number, radiusKm?: number): Promise<{
    count: number;
    radius_km: number;
    results: NewsItemSummary[];
  }> {
    const params: Record<string, number> = { lat, lng };
    if (radiusKm) params.radius_km = radiusKm;
    const { data } = await apiClient.get<{
      success: boolean;
      count: number;
      radius_km: number;
      results: NewsItemSummary[];
    }>('/location/nearby-news/', { params });
    return {
      count: data.count,
      radius_km: data.radius_km,
      results: data.results,
    };
  },

  async getSettings(): Promise<LocationSettingsInfo> {
    const { data } = await apiClient.get<{
      success: boolean;
      settings: LocationSettingsInfo;
    }>('/location/settings/');
    return data.settings;
  },
};
