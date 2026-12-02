import uuid

from django.conf import settings
from django.db import models


class CitizenProfile(models.Model):
    """Stores encrypted citizen identity metadata and verification lifecycle."""

    class IdentityType(models.TextChoices):
        NID = "NID", "National ID (NID)"
        BIRTH_CERTIFICATE = "BIRTH_CERTIFICATE", "Birth Certificate"

    class Profession(models.TextChoices):
        STUDENT = "Student", "Student"
        TEACHER = "Teacher", "Teacher"
        GOVERNMENT_EMPLOYEE = "Government Employee", "Government Employee"
        PRIVATE_EMPLOYEE = "Private Employee", "Private Employee"
        BUSINESS_OWNER = "Business Owner", "Business Owner"
        OTHER = "Other", "Other"

    class IdentityVerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    class AccountStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACTIVE = "ACTIVE", "Active"
        SUSPENDED = "SUSPENDED", "Suspended"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="citizen_profile",
    )
    registration_reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        db_index=True,
    )
    full_name = models.CharField(max_length=100)
    identity_type = models.CharField(
        max_length=24,
        choices=IdentityType.choices,
    )
    identity_number_encrypted = models.TextField()
    identity_number_lookup_hash = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
    )
    identity_last4 = models.CharField(max_length=4)
    identity_length = models.PositiveSmallIntegerField(default=10)
    phone_number = models.CharField(max_length=20, unique=True, db_index=True)
    profession = models.CharField(max_length=40, choices=Profession.choices)
    institution_name = models.CharField(max_length=120, blank=True, default="")
    phone_verified = models.BooleanField(default=False)
    identity_verification_status = models.CharField(
        max_length=16,
        choices=IdentityVerificationStatus.choices,
        default=IdentityVerificationStatus.PENDING,
    )
    account_status = models.CharField(
        max_length=16,
        choices=AccountStatus.choices,
        default=AccountStatus.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_citizen_profile"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"CitizenProfile<{self.id}:{self.identity_type}:****{self.identity_last4}>"


class OTPChallenge(models.Model):
    """Transaction-safe, hashed one-time password challenge for registration and login."""

    class Purpose(models.TextChoices):
        REGISTRATION = "REGISTRATION", "Registration"
        LOGIN = "LOGIN", "Login"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    citizen = models.ForeignKey(
        CitizenProfile,
        on_delete=models.CASCADE,
        related_name="otp_challenges",
    )
    purpose = models.CharField(max_length=20, choices=Purpose.choices)
    reference = models.UUIDField(default=uuid.uuid4, db_index=True)
    otp_hash = models.CharField(max_length=128)
    salt = models.CharField(max_length=32)
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    resend_count = models.PositiveSmallIntegerField(default=0)
    is_used = models.BooleanField(default=False)
    is_invalidated = models.BooleanField(default=False)
    expires_at = models.DateTimeField()
    last_sent_at = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "accounts_otp_challenge"
        indexes = [
            models.Index(fields=["citizen", "purpose", "is_used", "is_invalidated"]),
        ]

    def __str__(self) -> str:
        return f"OTPChallenge<{self.purpose}:{self.reference}>"


class IdentityVerificationReview(models.Model):
    """Immutable audit trail of identity verification decisions."""

    citizen = models.ForeignKey(
        CitizenProfile,
        on_delete=models.CASCADE,
        related_name="verification_reviews",
    )
    provider_name = models.CharField(max_length=50)
    decision = models.CharField(
        max_length=16,
        choices=CitizenProfile.IdentityVerificationStatus.choices,
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="identity_reviews_performed",
    )
    rejection_reason = models.TextField(blank=True, default="")
    reviewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "accounts_identity_verification_review"
        ordering = ["-reviewed_at"]

    def __str__(self) -> str:
        return f"VerificationReview<{self.citizen_id}:{self.decision}>"


class AuthAuditLog(models.Model):
    """Security audit log containing zero raw identity numbers, passwords, or OTPs."""

    citizen = models.ForeignKey(
        CitizenProfile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
    )
    event_type = models.CharField(max_length=64, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    success = models.BooleanField(default=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "accounts_auth_audit_log"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"AuthAuditLog<{self.event_type}:{self.success}>"
