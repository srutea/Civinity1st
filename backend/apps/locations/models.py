from django.db import models

from apps.accounts.models import CitizenProfile


class BangladeshArea(models.Model):
    """Bangladesh administrative area directory for discovery & event tagging."""

    class Level(models.TextChoices):
        DIVISION = "DIVISION", "Division"
        DISTRICT = "DISTRICT", "District"
        UPAZILA = "UPAZILA", "Upazila / Thana"

    name_en = models.CharField(max_length=80)
    name_bn = models.CharField(max_length=80, blank=True, default="")
    level = models.CharField(max_length=16, choices=Level.choices, db_index=True)
    pcode = models.CharField(max_length=24, unique=True)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="children",
    )
    center_lat = models.FloatField()
    center_lng = models.FloatField()
    default_radius_km = models.PositiveSmallIntegerField(default=15)

    class Meta:
        db_table = "locations_bangladesh_area"
        ordering = ["level", "name_en"]

    def __str__(self) -> str:
        if self.parent:
            return f"{self.name_en}, {self.parent.name_en}"
        return self.name_en


class LocationPolicy(models.Model):
    """Administrator-configured radii and GPS accuracy rules for local verification."""

    name = models.CharField(max_length=60, unique=True, default="default")
    default_discovery_radius_km = models.PositiveIntegerField(default=15)
    verification_radius_meters = models.PositiveIntegerField(default=3000)
    max_accuracy_meters = models.PositiveIntegerField(default=250)
    max_verifications_per_15m = models.PositiveSmallIntegerField(default=8)
    max_jump_km_per_5m = models.PositiveIntegerField(default=50)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "locations_policy"

    def __str__(self) -> str:
        return (
            f"LocationPolicy<{self.name}: radius={self.verification_radius_meters}m, "
            f"acc<={self.max_accuracy_meters}m>"
        )


class CitizenLocationState(models.Model):
    """Stores minimal non-precise location status & coarse area for an authenticated citizen."""

    class PermissionStatus(models.TextChoices):
        GRANTED = "GRANTED", "Granted"
        DENIED = "DENIED", "Denied"
        UNAVAILABLE = "UNAVAILABLE", "Unavailable"
        UNKNOWN = "UNKNOWN", "Unknown"

    citizen = models.OneToOneField(
        CitizenProfile,
        on_delete=models.CASCADE,
        related_name="location_state",
    )
    permission_status = models.CharField(
        max_length=16,
        choices=PermissionStatus.choices,
        default=PermissionStatus.UNKNOWN,
    )
    resolved_area = models.ForeignKey(
        BangladeshArea,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="active_citizens",
    )
    accuracy_bucket = models.CharField(max_length=24, blank=True, default="")
    location_updated_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "locations_citizen_state"

    def __str__(self) -> str:
        return f"CitizenLocationState<{self.citizen_id}:{self.permission_status}>"
