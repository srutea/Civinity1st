export type NewsCategory =
  | 'BREAKING'
  | 'TRAFFIC'
  | 'WEATHER_FLOOD'
  | 'UTILITIES'
  | 'PUBLIC_SAFETY'
  | 'HEALTH'
  | 'CIVIC_ISSUE'
  | 'RUMOR_ALERT';

export type OfficialVerificationStatus =
  | 'NEW'
  | 'PENDING_REVIEW'
  | 'VERIFIED'
  | 'NOT_VERIFIED';

export type AIVerdict =
  | 'LIKELY_ACCURATE'
  | 'NEEDS_CONTEXT'
  | 'MISLEADING_SIGNALS'
  | 'UNVERIFIABLE'
  | 'PENDING';

export type VerificationResponseType =
  | 'WITNESSED'
  | 'ACCURATE'
  | 'MISLEADING'
  | 'INCORRECT'
  | 'ADDITIONAL_EVIDENCE';

export interface BangladeshArea {
  id: number;
  name_en: string;
  name_bn: string;
  level: 'DIVISION' | 'DISTRICT' | 'UPAZILA';
  pcode: string;
  parent_id: number | null;
  parent_name: string;
  display_label: string;
  center_lat: number;
  center_lng: number;
  default_radius_km: number;
}

export interface LocationPolicyInfo {
  default_discovery_radius_km: number;
  verification_radius_meters: number;
  max_accuracy_meters: number;
}

export interface VerificationEvidenceItem {
  id: string;
  response_type: VerificationResponseType;
  explanation: string;
  evidence_url: string;
  evidence_note: string;
  distance_bucket: string;
  submitted_by_label: string;
  verified_at: string;
}

export interface VerificationSummary {
  total_eligible_participants: number;
  total_responses: number;
  supporting_responses: number;
  contradicting_responses: number;
  evidence_count: number;
  evidence_items?: VerificationEvidenceItem[];
  ai_analysis?: {
    verdict: AIVerdict;
    confidence: number;
    summary: string;
  };
  official_verification_status?: OfficialVerificationStatus;
}

export interface NewsItemSummary {
  id: string;
  title: string;
  summary: string;
  category: NewsCategory;
  event_latitude: number;
  event_longitude: number;
  event_location_label: string;
  area_id: number | null;
  area_name: string;
  verification_radius_meters: number;
  distance_meters: number | null;
  official_verification_status: OfficialVerificationStatus;
  ai_verdict: AIVerdict;
  ai_confidence: number;
  ai_summary: string;
  source_name: string;
  is_breaking: boolean;
  created_at: string;
  verification_summary: VerificationSummary;
}

export interface MyNewsVerification {
  id: string;
  response_type: VerificationResponseType;
  explanation: string;
  evidence_url: string;
  evidence_note: string;
  distance_bucket: string;
  verified_at: string;
}

export interface NewsItemDetail extends NewsItemSummary {
  body: string;
  source_url: string;
  updated_at: string;
  my_verification: MyNewsVerification | null;
}

export interface EligibilityCheckResponse {
  success: boolean;
  eligible: boolean;
  reason_code:
    | 'ELIGIBLE'
    | 'OUTSIDE_RADIUS'
    | 'LOW_ACCURACY'
    | 'SUSPICIOUS_ACTIVITY'
    | 'UNVERIFIED_CITIZEN'
    | 'ALREADY_SUBMITTED';
  reason?: string;
  message: string;
  distance?: number;
  allowed_radius?: number;
  required_radius_meters: number;
  max_accuracy_meters: number;
  distance_bucket: string;
  already_submitted: boolean;
  event_location_label: string;
}

export interface SubmitVerificationPayload {
  latitude: number;
  longitude: number;
  accuracy_meters: number;
  timestamp?: string;
  response_type: VerificationResponseType;
  explanation?: string;
  evidence_url?: string;
  evidence_note?: string;
}

export interface SubmitVerificationResponse {
  success: boolean;
  message: string;
  verification: {
    id: string;
    response_type: VerificationResponseType;
    distance_bucket: string;
    verified_at: string;
  };
  verification_summary: VerificationSummary;
}
