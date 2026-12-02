from dataclasses import dataclass
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import CitizenProfile
from apps.locations.services.geo_service import (
    bucket_accuracy,
    bucket_distance,
    calculate_distance_meters,
    get_active_location_policy,
    validate_coordinates,
    validate_location_freshness,
)
from apps.reports.models import NewsItem
from apps.verification.models import (
    NewsEvidenceAttachment,
    NewsVerificationResponse,
    VerificationActivityLog,
)

SUPPORTING_TYPES = {
    NewsVerificationResponse.ResponseType.WITNESSED,
    NewsVerificationResponse.ResponseType.ACCURATE,
}
CONTRADICTING_TYPES = {
    NewsVerificationResponse.ResponseType.MISLEADING,
    NewsVerificationResponse.ResponseType.INCORRECT,
}
EXPLANATION_REQUIRED_TYPES = {
    NewsVerificationResponse.ResponseType.MISLEADING,
    NewsVerificationResponse.ResponseType.INCORRECT,
    NewsVerificationResponse.ResponseType.ADDITIONAL_EVIDENCE,
}


class LocationVerificationError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class EligibilityReport:
    eligible: bool
    reason_code: str
    message: str
    distance_meters: float
    required_radius_meters: int
    max_accuracy_meters: int
    distance_bucket: str
    already_submitted: bool
    event_location_label: str


class LocationBasedVerificationService:
    """Evaluates foreground GPS eligibility & stores privacy-preserving local verifications."""

    @staticmethod
    def _effective_radius(news: NewsItem) -> int:
        policy = get_active_location_policy()
        if news.verification_radius_meters:
            return min(news.verification_radius_meters, policy.verification_radius_meters)
        return policy.verification_radius_meters

    @staticmethod
    def _detect_suspicious_activity(
        citizen: CitizenProfile,
        news: NewsItem,
    ) -> str | None:
        policy = get_active_location_policy()
        now = timezone.now()

        recent_count = VerificationActivityLog.objects.filter(
            citizen=citizen,
            action="SUBMISSION",
            created_at__gte=now - timedelta(minutes=15),
        ).count()
        if recent_count >= policy.max_verifications_per_15m:
            return "Suspicious rapid verification frequency detected. Please try again later."

        recent_verifications = (
            NewsVerificationResponse.objects.filter(
                citizen=citizen,
                verified_at__gte=now - timedelta(minutes=5),
            )
            .exclude(news_id=news.id)
            .select_related("news")
        )
        for prev in recent_verifications:
            jump_meters = calculate_distance_meters(
                prev.news.event_latitude,
                prev.news.event_longitude,
                news.event_latitude,
                news.event_longitude,
            )
            if jump_meters > policy.max_jump_km_per_5m * 1000:
                return (
                    "Location verification paused due to rapid multi-city distance change."
                )

        return None

    @classmethod
    def check_eligibility(
        cls,
        citizen: CitizenProfile | None,
        news: NewsItem,
        latitude: float,
        longitude: float,
        accuracy_meters: float,
        timestamp_value=None,
        allow_existing_update: bool = False,
    ) -> EligibilityReport:
        policy = get_active_location_policy()
        required_radius = cls._effective_radius(news)

        try:
            lat, lng = validate_coordinates(latitude, longitude)
            acc = float(accuracy_meters)
            if acc < 0:
                raise ValueError("Negative GPS accuracy.")
            validate_location_freshness(timestamp_value, policy.max_location_age_seconds)
        except (TypeError, ValueError) as exc:
            raise LocationVerificationError(
                "INVALID_COORDINATES",
                str(exc) or "Valid fresh foreground GPS coordinates and accuracy are required.",
                status_code=400,
            ) from exc

        distance_meters = round(
            calculate_distance_meters(lat, lng, news.event_latitude, news.event_longitude),
            1,
        )
        dist_bucket = bucket_distance(distance_meters)

        if citizen is None or (
            citizen.account_status != CitizenProfile.AccountStatus.ACTIVE
            or citizen.identity_verification_status
            != CitizenProfile.IdentityVerificationStatus.VERIFIED
            or not citizen.phone_verified
        ):
            VerificationActivityLog.objects.create(
                news=news,
                citizen=citizen,
                action="ELIGIBILITY_CHECK",
                eligibility_result=NewsVerificationResponse.EligibilityResult.UNVERIFIED_CITIZEN,
                event_location_reference=news.event_location_label,
            )
            return EligibilityReport(
                eligible=False,
                reason_code="UNVERIFIED_CITIZEN",
                message=(
                    "Only verified citizens can participate in local verification. "
                    "You can still read this news and view verification results."
                ),
                distance_meters=distance_meters,
                required_radius_meters=required_radius,
                max_accuracy_meters=policy.max_accuracy_meters,
                distance_bucket=dist_bucket,
                already_submitted=False,
                event_location_label=news.event_location_label,
            )

        already = NewsVerificationResponse.objects.filter(
            news=news, citizen=citizen
        ).exists()
        if already and not allow_existing_update:
            return EligibilityReport(
                eligible=False,
                reason_code="ALREADY_SUBMITTED",
                message="You have already submitted a local verification response for this news item.",
                distance_meters=distance_meters,
                required_radius_meters=required_radius,
                max_accuracy_meters=policy.max_accuracy_meters,
                distance_bucket=dist_bucket,
                already_submitted=True,
                event_location_label=news.event_location_label,
            )

        suspicious_msg = cls._detect_suspicious_activity(citizen, news)
        if suspicious_msg:
            VerificationActivityLog.objects.create(
                news=news,
                citizen=citizen,
                action="BLOCKED",
                eligibility_result=NewsVerificationResponse.EligibilityResult.SUSPICIOUS_ACTIVITY,
                event_location_reference=news.event_location_label,
            )
            return EligibilityReport(
                eligible=False,
                reason_code="SUSPICIOUS_ACTIVITY",
                message=suspicious_msg,
                distance_meters=distance_meters,
                required_radius_meters=required_radius,
                max_accuracy_meters=policy.max_accuracy_meters,
                distance_bucket=dist_bucket,
                already_submitted=already,
                event_location_label=news.event_location_label,
            )

        if acc > policy.max_accuracy_meters:
            VerificationActivityLog.objects.create(
                news=news,
                citizen=citizen,
                action="ELIGIBILITY_CHECK",
                eligibility_result=NewsVerificationResponse.EligibilityResult.LOW_ACCURACY,
                event_location_reference=news.event_location_label,
            )
            return EligibilityReport(
                eligible=False,
                reason_code="LOW_ACCURACY",
                message=(
                    f"GPS accuracy is too low ({int(acc)}m). Need accuracy within "
                    f"{policy.max_accuracy_meters}m to verify locally. You can still view the news."
                ),
                distance_meters=distance_meters,
                required_radius_meters=required_radius,
                max_accuracy_meters=policy.max_accuracy_meters,
                distance_bucket=dist_bucket,
                already_submitted=already,
                event_location_label=news.event_location_label,
            )

        if distance_meters > required_radius:
            VerificationActivityLog.objects.create(
                news=news,
                citizen=citizen,
                action="ELIGIBILITY_CHECK",
                eligibility_result=NewsVerificationResponse.EligibilityResult.OUTSIDE_RADIUS,
                event_location_reference=news.event_location_label,
            )
            return EligibilityReport(
                eligible=False,
                reason_code="OUTSIDE_RADIUS",
                message=(
                    f"You appear outside the {required_radius / 1000:.1f} km local "
                    "verification zone for this event. You can view the news, but cannot "
                    "participate in local verification."
                ),
                distance_meters=distance_meters,
                required_radius_meters=required_radius,
                max_accuracy_meters=policy.max_accuracy_meters,
                distance_bucket=dist_bucket,
                already_submitted=already,
                event_location_label=news.event_location_label,
            )

        VerificationActivityLog.objects.create(
            news=news,
            citizen=citizen,
            action="ELIGIBILITY_CHECK",
            eligibility_result=NewsVerificationResponse.EligibilityResult.ELIGIBLE,
            event_location_reference=news.event_location_label,
        )
        return EligibilityReport(
            eligible=True,
            reason_code="ELIGIBLE",
            message=(
                f"You are within the {required_radius / 1000:.1f} km event radius "
                "and eligible to submit a local verification."
            ),
            distance_meters=distance_meters,
            required_radius_meters=required_radius,
            max_accuracy_meters=policy.max_accuracy_meters,
            distance_bucket=dist_bucket,
            already_submitted=already,
            event_location_label=news.event_location_label,
        )

    @classmethod
    def submit_verification(
        cls,
        citizen: CitizenProfile,
        news: NewsItem,
        latitude: float,
        longitude: float,
        accuracy_meters: float,
        response_type: str,
        explanation: str = "",
        evidence_url: str = "",
        evidence_note: str = "",
        timestamp_value=None,
        allow_update: bool = False,
    ) -> NewsVerificationResponse:
        """Re-verify location eligibility on backend inside atomic transaction and save/update."""
        if response_type not in NewsVerificationResponse.ResponseType.values:
            raise LocationVerificationError(
                "INVALID_RESPONSE_TYPE", "Unsupported verification option."
            )

        cleaned_explanation = explanation.strip()
        cleaned_evidence_url = evidence_url.strip()
        cleaned_evidence_note = evidence_note.strip()

        if response_type in EXPLANATION_REQUIRED_TYPES and (
            len(cleaned_explanation) < 10 and not cleaned_evidence_url and not cleaned_evidence_note
        ):
            raise LocationVerificationError(
                "EXPLANATION_REQUIRED",
                "Please provide at least 10 characters of explanation or supporting evidence for this option.",
            )

        report = cls.check_eligibility(
            citizen=citizen,
            news=news,
            latitude=latitude,
            longitude=longitude,
            accuracy_meters=accuracy_meters,
            timestamp_value=timestamp_value,
            allow_existing_update=allow_update,
        )
        if not report.eligible:
            status_code = 409 if report.reason_code == "ALREADY_SUBMITTED" else 403
            raise LocationVerificationError(report.reason_code, report.message, status_code)

        try:
            with transaction.atomic():
                existing = NewsVerificationResponse.objects.select_for_update().filter(
                    news=news, citizen=citizen
                ).first()

                if existing and not allow_update:
                    raise LocationVerificationError(
                        "ALREADY_SUBMITTED",
                        "You have already submitted a local verification for this news item.",
                        status_code=409,
                    )

                if existing and allow_update:
                    existing.response_type = response_type
                    existing.explanation = cleaned_explanation
                    existing.evidence_url = cleaned_evidence_url
                    existing.evidence_note = cleaned_evidence_note
                    existing.distance_bucket = report.distance_bucket
                    existing.accuracy_bucket = bucket_accuracy(float(accuracy_meters))
                    existing.save()
                    record = existing
                else:
                    record = NewsVerificationResponse.objects.create(
                        news=news,
                        citizen=citizen,
                        response_type=response_type,
                        explanation=cleaned_explanation,
                        evidence_url=cleaned_evidence_url,
                        evidence_note=cleaned_evidence_note,
                        event_location_reference=news.event_location_label,
                        eligibility_result=NewsVerificationResponse.EligibilityResult.ELIGIBLE,
                        distance_bucket=report.distance_bucket,
                        accuracy_bucket=bucket_accuracy(float(accuracy_meters)),
                    )

                VerificationActivityLog.objects.create(
                    news=news,
                    citizen=citizen,
                    action="SUBMISSION",
                    eligibility_result=NewsVerificationResponse.EligibilityResult.ELIGIBLE,
                    event_location_reference=news.event_location_label,
                )
        except IntegrityError as exc:
            raise LocationVerificationError(
                "ALREADY_SUBMITTED",
                "Duplicate verification submission blocked.",
                status_code=409,
            ) from exc

        return record

    @staticmethod
    def build_verification_summary(news: NewsItem) -> dict:
        responses = list(
            NewsVerificationResponse.objects.filter(news=news).select_related("citizen")
        )
        supporting = sum(1 for r in responses if r.response_type in SUPPORTING_TYPES)
        contradicting = sum(1 for r in responses if r.response_type in CONTRADICTING_TYPES)

        evidence_items = [
            {
                "id": str(r.id),
                "response_type": r.response_type,
                "explanation": r.explanation,
                "evidence_url": r.evidence_url,
                "evidence_note": r.evidence_note,
                "distance_bucket": r.distance_bucket,
                "submitted_by_label": f"Verified Citizen ({r.distance_bucket})",
                "verified_at": r.verified_at.isoformat(),
            }
            for r in responses
            if r.explanation or r.evidence_url or r.evidence_note
        ]

        attachments = list(NewsEvidenceAttachment.objects.filter(news=news))
        for att in attachments:
            evidence_items.append(
                {
                    "id": str(att.id),
                    "response_type": "ADDITIONAL_EVIDENCE",
                    "explanation": att.note,
                    "evidence_url": att.evidence_url or (att.file.url if att.file else ""),
                    "evidence_note": f"{att.media_type} attachment ({att.original_filename})"
                    if att.original_filename
                    else att.media_type,
                    "distance_bucket": "Uploaded Evidence",
                    "submitted_by_label": "Verified Citizen Evidence",
                    "verified_at": att.created_at.isoformat(),
                }
            )

        eligible_participants_count = (
            VerificationActivityLog.objects.filter(
                news=news,
                eligibility_result=NewsVerificationResponse.EligibilityResult.ELIGIBLE,
                citizen__isnull=False,
            )
            .values("citizen_id")
            .distinct()
            .count()
        )
        total_responses = len(responses)
        eligible_total = max(eligible_participants_count, total_responses)

        return {
            "total_eligible_participants": eligible_total,
            "total_responses": total_responses,
            "supporting_responses": supporting,
            "contradicting_responses": contradicting,
            "evidence_count": len(evidence_items),
            "evidence_items": evidence_items,
            "ai_analysis": {
                "verdict": news.ai_verdict,
                "confidence": news.ai_confidence,
                "summary": news.ai_summary,
            },
            "official_verification_status": news.official_verification_status,
        }
