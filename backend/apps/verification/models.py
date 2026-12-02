import uuid

from django.db import models

from apps.accounts.models import CitizenProfile
from apps.reports.models import NewsItem


class NewsVerificationResponse(models.Model):
    """Stores location-eligible citizen verification response without precise citizen GPS."""

    class ResponseType(models.TextChoices):
        WITNESSED = "WITNESSED", "I witnessed this event."
        ACCURATE = "ACCURATE", "This information is accurate."
        MISLEADING = "MISLEADING", "This information is misleading."
        INCORRECT = "INCORRECT", "This information is incorrect."
        ADDITIONAL_EVIDENCE = "ADDITIONAL_EVIDENCE", "I have additional evidence."

    class EligibilityResult(models.TextChoices):
        ELIGIBLE = "ELIGIBLE", "Eligible"
        OUTSIDE_RADIUS = "OUTSIDE_RADIUS", "Outside Verification Radius"
        LOW_ACCURACY = "LOW_ACCURACY", "Insufficient GPS Accuracy"
        SUSPICIOUS_ACTIVITY = "SUSPICIOUS_ACTIVITY", "Suspicious Activity Detected"
        UNVERIFIED_CITIZEN = "UNVERIFIED_CITIZEN", "Verified Citizen Required"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    news = models.ForeignKey(
        NewsItem,
        on_delete=models.CASCADE,
        related_name="verification_responses",
    )
    citizen = models.ForeignKey(
        CitizenProfile,
        on_delete=models.CASCADE,
        related_name="news_verifications",
    )
    response_type = models.CharField(max_length=24, choices=ResponseType.choices)
    explanation = models.TextField(blank=True, default="")
    evidence_url = models.URLField(blank=True, default="")
    evidence_note = models.TextField(blank=True, default="")
    event_location_reference = models.CharField(max_length=160)
    eligibility_result = models.CharField(
        max_length=24,
        choices=EligibilityResult.choices,
        default=EligibilityResult.ELIGIBLE,
    )
    distance_bucket = models.CharField(max_length=24, default="0-500m")
    accuracy_bucket = models.CharField(max_length=24, default="<=50m")
    verified_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "verification_news_response"
        ordering = ["-verified_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["news", "citizen"],
                name="unique_citizen_verification_per_news",
            )
        ]

    def __str__(self) -> str:
        return f"Verification<{self.news_id}:{self.citizen_id}:{self.response_type}>"


class VerificationActivityLog(models.Model):
    """Privacy-preserving eligibility & anti-abuse audit log (no raw GPS stored)."""

    news = models.ForeignKey(
        NewsItem,
        on_delete=models.CASCADE,
        related_name="eligibility_logs",
    )
    citizen = models.ForeignKey(
        CitizenProfile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="verification_activity_logs",
    )
    action = models.CharField(max_length=32)  # ELIGIBILITY_CHECK | SUBMISSION | BLOCKED
    eligibility_result = models.CharField(max_length=24)
    event_location_reference = models.CharField(max_length=160, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "verification_activity_log"
        ordering = ["-created_at"]


class NewsEvidenceAttachment(models.Model):
    """Validated supporting media/document evidence attached by a verified citizen."""

    class MediaType(models.TextChoices):
        IMAGE = "IMAGE", "Image"
        VIDEO = "VIDEO", "Video"
        DOCUMENT = "DOCUMENT", "Document"
        LINK = "LINK", "External Link"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    news = models.ForeignKey(
        NewsItem,
        on_delete=models.CASCADE,
        related_name="evidence_attachments",
    )
    citizen = models.ForeignKey(
        CitizenProfile,
        on_delete=models.CASCADE,
        related_name="evidence_submissions",
    )
    file = models.FileField(upload_to="verification_evidence/", null=True, blank=True)
    media_type = models.CharField(
        max_length=16, choices=MediaType.choices, default=MediaType.LINK
    )
    original_filename = models.CharField(max_length=160, blank=True, default="")
    file_size_bytes = models.PositiveIntegerField(default=0)
    note = models.TextField(blank=True, default="")
    evidence_url = models.URLField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "verification_evidence_attachment"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Evidence<{self.news_id}:{self.media_type}>"
