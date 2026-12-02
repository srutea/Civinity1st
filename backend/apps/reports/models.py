import uuid

from django.db import models

from apps.accounts.models import CitizenProfile
from apps.locations.models import BangladeshArea


class NewsItem(models.Model):
    """Location-anchored news report or local civic incident."""

    class Category(models.TextChoices):
        BREAKING = "BREAKING", "Breaking News"
        TRAFFIC = "TRAFFIC", "Traffic & Roads"
        WEATHER_FLOOD = "WEATHER_FLOOD", "Weather & Flood"
        UTILITIES = "UTILITIES", "Utilities & Power"
        PUBLIC_SAFETY = "PUBLIC_SAFETY", "Public Safety"
        HEALTH = "HEALTH", "Health & Hospitals"
        CIVIC_ISSUE = "CIVIC_ISSUE", "Civic Issue"
        RUMOR_ALERT = "RUMOR_ALERT", "Rumor Alert"

    class OfficialStatus(models.TextChoices):
        NEW = "NEW", "New"
        PENDING_REVIEW = "PENDING_REVIEW", "Pending Review"
        VERIFIED = "VERIFIED", "Verified"
        NOT_VERIFIED = "NOT_VERIFIED", "Not Verified"

    class AIVerdict(models.TextChoices):
        LIKELY_ACCURATE = "LIKELY_ACCURATE", "Likely Accurate"
        NEEDS_CONTEXT = "NEEDS_CONTEXT", "Needs Context"
        MISLEADING_SIGNALS = "MISLEADING_SIGNALS", "Misleading Signals"
        UNVERIFIABLE = "UNVERIFIABLE", "Unverifiable"
        PENDING = "PENDING", "Pending AI Analysis"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    author = models.ForeignKey(
        CitizenProfile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="submitted_news",
    )
    title = models.CharField(max_length=180)
    summary = models.CharField(max_length=320)
    body = models.TextField()
    category = models.CharField(
        max_length=24,
        choices=Category.choices,
        default=Category.BREAKING,
        db_index=True,
    )

    # Event coordinates (strictly separate from citizen live coordinates)
    event_latitude = models.FloatField(db_index=True)
    event_longitude = models.FloatField(db_index=True)
    event_location_label = models.CharField(max_length=140)
    area = models.ForeignKey(
        BangladeshArea,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="news_items",
    )
    verification_radius_meters = models.PositiveIntegerField(default=3000)

    # Official human/institutional status (never auto-flipped by majority vote)
    official_verification_status = models.CharField(
        max_length=20,
        choices=OfficialStatus.choices,
        default=OfficialStatus.NEW,
        db_index=True,
    )

    # AI credibility assessment (kept separate from community responses)
    ai_verdict = models.CharField(
        max_length=24,
        choices=AIVerdict.choices,
        default=AIVerdict.PENDING,
    )
    ai_confidence = models.FloatField(default=0.0)
    ai_summary = models.TextField(blank=True, default="")

    source_name = models.CharField(max_length=100, blank=True, default="Citizen Report")
    source_url = models.URLField(blank=True, default="")
    media_file = models.FileField(upload_to="news_media/", null=True, blank=True)
    media_type = models.CharField(max_length=20, blank=True, default="")
    is_breaking = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "reports_news_item"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"NewsItem<{self.id}:{self.title[:35]}>"
