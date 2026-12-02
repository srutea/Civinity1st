import axios, { AxiosError } from 'axios';
import { Platform } from 'react-native';

import { apiClient } from '../../api/client';
import {
  BangladeshArea,
  EligibilityCheckResponse,
  LocationPolicyInfo,
  NewsItemDetail,
  NewsItemSummary,
  SubmitVerificationPayload,
  SubmitVerificationResponse,
} from '../../types/news';
import { STATIC_AREAS, STATIC_NEWS, STATIC_POLICY } from './staticPreviewData';

const isGitHubPagesStaticHost =
  Platform.OS === 'web' &&
  typeof window !== 'undefined' &&
  window.location.hostname.endsWith('github.io') &&
  !process.env.EXPO_PUBLIC_API_URL &&
  !process.env.EXPO_PUBLIC_API_BASE_URL;

export class NewsServiceError extends Error {
  readonly code: string;

  constructor(code: string, message: string) {
    super(message);
    this.name = 'NewsServiceError';
    this.code = code;
  }
}

function mapNewsError(err: unknown): NewsServiceError {
  if (axios.isAxiosError(err)) {
    const axiosErr = err as AxiosError<{ code?: string; message?: string; detail?: string }>;
    if (!axiosErr.response) {
      return new NewsServiceError(
        'NETWORK_ERROR',
        'Unable to reach Civinity server. Check your connection and retry.'
      );
    }
    const { data, status } = axiosErr.response;
    return new NewsServiceError(
      data?.code ?? (status >= 500 ? 'SERVER_ERROR' : 'REQUEST_FAILED'),
      data?.message || data?.detail || 'Request could not be completed.'
    );
  }
  return new NewsServiceError(
    'UNKNOWN_ERROR',
    err instanceof Error ? err.message : 'An unexpected error occurred.'
  );
}

export interface FeedQueryParams {
  lat?: number | null;
  lng?: number | null;
  areaId?: number | null;
  radiusKm?: number | null;
  category?: string;
  status?: string;
  q?: string;
}

export const newsService = {
  async fetchAreas(query?: string): Promise<{
    areas: BangladeshArea[];
    policy: LocationPolicyInfo;
  }> {
    if (isGitHubPagesStaticHost) {
      const q = query?.trim().toLowerCase() ?? '';
      const filtered = q
        ? STATIC_AREAS.filter((a) => a.display_label.toLowerCase().includes(q))
        : STATIC_AREAS;
      return { areas: filtered, policy: STATIC_POLICY };
    }
    try {
      const params = query ? { q: query } : undefined;
      const { data } = await apiClient.get<{
        success: boolean;
        areas: BangladeshArea[];
        policy: LocationPolicyInfo;
      }>('/locations/areas/', { params });
      return { areas: data.areas, policy: data.policy };
    } catch (err) {
      throw mapNewsError(err);
    }
  },

  async resolveNearestArea(lat: number, lng: number): Promise<BangladeshArea | null> {
    if (isGitHubPagesStaticHost) {
      return STATIC_AREAS[0];
    }
    try {
      const { data } = await apiClient.get<{
        success: boolean;
        area: BangladeshArea | null;
      }>('/locations/resolve/', { params: { lat, lng } });
      return data.area;
    } catch (err) {
      throw mapNewsError(err);
    }
  },

  async fetchNewsFeed(filters: FeedQueryParams): Promise<{
    count: number;
    policy: LocationPolicyInfo;
    results: NewsItemSummary[];
  }> {
    if (isGitHubPagesStaticHost) {
      let items = [...STATIC_NEWS];
      if (filters.category && filters.category !== 'ALL') {
        items = items.filter((i) => i.category === filters.category);
      }
      if (filters.areaId) {
        items = items.filter((i) => i.area_id === filters.areaId);
      }
      if (filters.q?.trim()) {
        const q = filters.q.trim().toLowerCase();
        items = items.filter(
          (i) =>
            i.title.toLowerCase().includes(q) ||
            i.event_location_label.toLowerCase().includes(q)
        );
      }
      return { count: items.length, policy: STATIC_POLICY, results: items };
    }
    try {
      const params: Record<string, string | number> = {};
      if (filters.lat !== undefined && filters.lat !== null) params.lat = filters.lat;
      if (filters.lng !== undefined && filters.lng !== null) params.lng = filters.lng;
      if (filters.areaId !== undefined && filters.areaId !== null) params.area_id = filters.areaId;
      if (filters.radiusKm !== undefined && filters.radiusKm !== null) {
        params.radius_km = filters.radiusKm;
      }
      if (filters.category && filters.category !== 'ALL') params.category = filters.category;
      if (filters.status && filters.status !== 'ALL') params.status = filters.status;
      if (filters.q?.trim()) params.q = filters.q.trim();

      const { data } = await apiClient.get<{
        success: boolean;
        count: number;
        policy: LocationPolicyInfo;
        results: NewsItemSummary[];
      }>('/news/', { params });
      return {
        count: data.count,
        policy: data.policy,
        results: data.results,
      };
    } catch (err) {
      throw mapNewsError(err);
    }
  },

  async fetchNearbyNews(lat: number, lng: number, radiusKm?: number): Promise<{
    count: number;
    radius_km: number;
    results: NewsItemSummary[];
  }> {
    try {
      const params: Record<string, number> = { lat, lng };
      if (radiusKm) params.radius_km = radiusKm;
      const { data } = await apiClient.get<{
        success: boolean;
        count: number;
        radius_km: number;
        results: NewsItemSummary[];
      }>('/news/nearby/', { params });
      return {
        count: data.count,
        radius_km: data.radius_km,
        results: data.results,
      };
    } catch (err) {
      throw mapNewsError(err);
    }
  },

  async fetchNewsDetail(
    newsId: string,
    coords?: { lat: number; lng: number } | null
  ): Promise<NewsItemDetail> {
    if (isGitHubPagesStaticHost) {
      const found = STATIC_NEWS.find((n) => n.id === newsId) ?? STATIC_NEWS[0];
      return found;
    }
    try {
      const params = coords ? { lat: coords.lat, lng: coords.lng } : undefined;
      const { data } = await apiClient.get<{
        success: boolean;
        news: NewsItemDetail;
      }>(`/news/${newsId}/`, { params });
      return data.news;
    } catch (err) {
      throw mapNewsError(err);
    }
  },

  async checkVerificationEligibility(
    newsId: string,
    coords: { latitude: number; longitude: number; accuracy_meters: number; timestamp?: string }
  ): Promise<EligibilityCheckResponse> {
    try {
      const { data } = await apiClient.post<EligibilityCheckResponse>(
        `/news/${newsId}/check-eligibility/`,
        coords
      );
      return data;
    } catch (err) {
      throw mapNewsError(err);
    }
  },

  async submitLocationVerification(
    newsId: string,
    payload: SubmitVerificationPayload,
    isUpdate = false
  ): Promise<SubmitVerificationResponse> {
    try {
      const { data } = isUpdate
        ? await apiClient.put<SubmitVerificationResponse>(
            `/news/${newsId}/verify/`,
            payload
          )
        : await apiClient.post<SubmitVerificationResponse>(
            `/news/${newsId}/verify/`,
            payload
          );
      return data;
    } catch (err) {
      throw mapNewsError(err);
    }
  },

  async submitEvidence(
    newsId: string,
    payload: { note?: string; evidence_url?: string }
  ): Promise<void> {
    try {
      await apiClient.post(`/news/${newsId}/evidence/`, payload);
    } catch (err) {
      throw mapNewsError(err);
    }
  },
};
