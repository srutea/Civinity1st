import re
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.accounts.models import (
    AuthAuditLog,
    CitizenProfile,
    IdentityVerificationReview,
    OTPChallenge,
)
from apps.accounts.providers.mock_provider import (
    ExternalVerificationProvider,
    ManualAdminReviewProvider,
    MockIdentityVerificationProvider,
)

from .encryption_service import (
    compute_identity_lookup_hash,
    encrypt_identity_number,
    normalize_identity_number,
)
from .otp_service import issue_otp, verify_otp_challenge
from .rate_limit_service import enforce_rate_limit

User = get_user_model()

BD_LOCAL_PHONE = re.compile(r"^01[3-9]\d{8}$")
BD_E164_PHONE = re.compile(r"^\+8801[3-9]\d{8}$")


class RegistrationDomainError(Exception):
    def __init__(
        self, code: str, message: str, field: str | None = None, status_code: int = 400
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.field = field
        self.status_code = status_code


def normalize_bangladesh_phone(raw_phone: str) -> str:
    cleaned = re.sub(r"[\s\-()]", "", raw_phone.strip())
    if BD_E164_PHONE.match(cleaned):
        return cleaned
    if BD_LOCAL_PHONE.match(cleaned):
        return f"+88{cleaned}"
    if re.match(r"^8801[3-9]\d{8}$", cleaned):
        return f"+{cleaned}"
    raise RegistrationDomainError(
        "VALIDATION_ERROR",
        "Enter a valid Bangladesh phone number (01XXXXXXXXX or +8801XXXXXXXXX).",
        field="phone_number",
    )


def validate_identity_number(identity_type: str, raw_number: str) -> str:
    rules = getattr(settings, "CITIZEN_IDENTITY_RULES", {})
    if identity_type not in rules:
        raise RegistrationDomainError(
            "VALIDATION_ERROR",
            "Invalid identity document type.",
            field="identity_type",
        )

    normalized = normalize_identity_number(identity_type, raw_number)
    rule = rules[identity_type]
    min_len = rule.get("min_length", 10)
    max_len = rule.get("max_length", 20)
    allowed_lengths = rule.get("allowed_lengths")
    pattern = rule.get("pattern", r"^[A-Za-z0-9-]+$")

    if not normalized or len(normalized) < min_len or len(normalized) > max_len:
        raise RegistrationDomainError(
            "VALIDATION_ERROR",
            f"Invalid {identity_type} number length.",
            field="identity_number",
        )
    if allowed_lengths and len(normalized) not in allowed_lengths:
        raise RegistrationDomainError(
            "VALIDATION_ERROR",
            f"Invalid {identity_type} number format.",
            field="identity_number",
        )
    if not re.match(pattern, normalized):
        raise RegistrationDomainError(
            "VALIDATION_ERROR",
            f"Invalid {identity_type} number characters.",
            field="identity_number",
        )
    return normalized


def get_identity_verification_provider():
    name = getattr(settings, "IDENTITY_VERIFICATION_PROVIDER", "manual").strip().lower()
    if name == "external":
        return ExternalVerificationProvider()
    if name == "mock":
        return MockIdentityVerificationProvider()
    return ManualAdminReviewProvider()


def register_citizen(validated_data: dict, ip_address: str | None = None) -> tuple[CitizenProfile, OTPChallenge]:
    """Create a pending citizen account with encrypted identity and issue registration OTP."""
    if ip_address:
        enforce_rate_limit("register_ip", ip_address, limit=15, window_seconds=900)

    full_name = validated_data["full_name"].strip()
    identity_type = validated_data["identity_type"]
    normalized_id = validate_identity_number(identity_type, validated_data["identity_number"])
    normalized_phone = normalize_bangladesh_phone(validated_data["phone_number"])
    profession = validated_data["profession"]
    institution_name = (validated_data.get("institution_name") or "").strip()

    if profession == CitizenProfile.Profession.STUDENT and not institution_name:
        raise RegistrationDomainError(
            "VALIDATION_ERROR",
            "Institution name is required for Student registrations.",
            field="institution_name",
        )

    lookup_hash = compute_identity_lookup_hash(identity_type, normalized_id)

    if CitizenProfile.objects.filter(identity_number_lookup_hash=lookup_hash).exists():
        raise RegistrationDomainError(
            "DUPLICATE_IDENTITY",
            "An account with this identity document already exists.",
            field="identity_number",
            status_code=409,
        )

    unique_phone_policy = getattr(settings, "CITIZEN_UNIQUE_PHONE_POLICY", True)
    if unique_phone_policy and CitizenProfile.objects.filter(phone_number=normalized_phone).exists():
        raise RegistrationDomainError(
            "DUPLICATE_PHONE",
            "This phone number is already registered with another account.",
            field="phone_number",
            status_code=409,
        )

    encrypted_id = encrypt_identity_number(normalized_id)
    last4 = normalized_id[-4:]

    try:
        with transaction.atomic():
            # Internal auth user with unusable password (citizen login is strictly passwordless)
            username = f"citizen_{uuid.uuid4().hex[:16]}"
            user = User.objects.create_user(username=username, password=None)
            user.set_unusable_password()
            user.save(update_fields=["password"])

            citizen = CitizenProfile.objects.create(
                user=user,
                full_name=full_name,
                identity_type=identity_type,
                identity_number_encrypted=encrypted_id,
                identity_number_lookup_hash=lookup_hash,
                identity_last4=last4,
                identity_length=len(normalized_id),
                phone_number=normalized_phone,
                profession=profession,
                institution_name=institution_name,
                phone_verified=False,
                identity_verification_status=CitizenProfile.IdentityVerificationStatus.PENDING,
                account_status=CitizenProfile.AccountStatus.PENDING,
            )

            AuthAuditLog.objects.create(
                citizen=citizen,
                event_type="CITIZEN_REGISTERED",
                ip_address=ip_address,
                success=True,
                metadata={"identity_type": identity_type, "profession": profession},
            )
    except IntegrityError as exc:
        raise RegistrationDomainError(
            "DUPLICATE_IDENTITY",
            "Registration could not be completed due to duplicate credentials.",
            status_code=409,
        ) from exc

    challenge = issue_otp(citizen, OTPChallenge.Purpose.REGISTRATION, ip_address=ip_address)
    return citizen, challenge


def verify_registration_phone_otp(
    registration_reference: str,
    otp_code: str,
    ip_address: str | None = None,
) -> CitizenProfile:
    """Confirm registration phone OTP and kick off separate identity verification workflow."""
    try:
        citizen = CitizenProfile.objects.get(registration_reference=registration_reference)
    except (CitizenProfile.DoesNotExist, ValueError) as exc:
        raise RegistrationDomainError(
            "NOT_FOUND",
            "Invalid registration reference.",
            status_code=404,
        ) from exc

    challenges = OTPChallenge.objects.filter(
        citizen=citizen,
        purpose=OTPChallenge.Purpose.REGISTRATION,
    )
    verify_otp_challenge(
        challenges,
        otp_code,
        ip_address=ip_address,
        reference_key=str(citizen.registration_reference),
    )

    with transaction.atomic():
        citizen = CitizenProfile.objects.select_for_update().get(pk=citizen.pk)
        citizen.phone_verified = True
        citizen.save(update_fields=["phone_verified", "updated_at"])

        # Phone verification NEVER auto-approves identity verification
        provider = get_identity_verification_provider()
        decision = provider.evaluate(citizen)
        citizen.identity_verification_status = decision.status
        if decision.status == CitizenProfile.IdentityVerificationStatus.VERIFIED:
            citizen.account_status = CitizenProfile.AccountStatus.ACTIVE
        else:
            citizen.account_status = CitizenProfile.AccountStatus.PENDING
        citizen.save(
            update_fields=[
                "identity_verification_status",
                "account_status",
                "updated_at",
            ]
        )

        IdentityVerificationReview.objects.create(
            citizen=citizen,
            provider_name=provider.name,
            decision=decision.status,
            rejection_reason="" if decision.status != "REJECTED" else decision.reason,
        )

        AuthAuditLog.objects.create(
            citizen=citizen,
            event_type="IDENTITY_VERIFICATION_QUEUED",
            ip_address=ip_address,
            success=True,
            metadata={"provider": provider.name, "status": decision.status},
        )

    return citizen


def update_registration_phone(
    registration_reference: str,
    raw_phone: str,
    ip_address: str | None = None,
) -> tuple[CitizenProfile, OTPChallenge]:
    """Allow updating unverified phone during registration and dispatch fresh OTP."""
    normalized_phone = normalize_bangladesh_phone(raw_phone)
    try:
        citizen = CitizenProfile.objects.get(registration_reference=registration_reference)
    except (CitizenProfile.DoesNotExist, ValueError) as exc:
        raise RegistrationDomainError("NOT_FOUND", "Invalid registration reference.", status_code=404) from exc

    if citizen.phone_verified:
        raise RegistrationDomainError(
            "ALREADY_VERIFIED",
            "Phone number has already been verified for this registration.",
            status_code=400,
        )

    if (
        getattr(settings, "CITIZEN_UNIQUE_PHONE_POLICY", True)
        and CitizenProfile.objects.filter(phone_number=normalized_phone)
        .exclude(pk=citizen.pk)
        .exists()
    ):
        raise RegistrationDomainError(
            "DUPLICATE_PHONE",
            "This phone number is already linked to another account.",
            field="phone_number",
            status_code=409,
        )

    citizen.phone_number = normalized_phone
    citizen.save(update_fields=["phone_number", "updated_at"])
    challenge = issue_otp(citizen, OTPChallenge.Purpose.REGISTRATION, ip_address=ip_address)
    return citizen, challenge


def admin_review_citizen_identity(
    citizen: CitizenProfile,
    reviewer,
    decision: str,
    rejection_reason: str = "",
    ip_address: str | None = None,
) -> CitizenProfile:
    """Authorized manual identity review workflow."""
    if decision not in (
        CitizenProfile.IdentityVerificationStatus.VERIFIED,
        CitizenProfile.IdentityVerificationStatus.REJECTED,
        CitizenProfile.IdentityVerificationStatus.PENDING,
    ):
        raise RegistrationDomainError("VALIDATION_ERROR", "Invalid verification decision.")

    with transaction.atomic():
        locked = CitizenProfile.objects.select_for_update().get(pk=citizen.pk)
        locked.identity_verification_status = decision
        if decision == CitizenProfile.IdentityVerificationStatus.VERIFIED:
            locked.account_status = CitizenProfile.AccountStatus.ACTIVE
        elif decision == CitizenProfile.IdentityVerificationStatus.REJECTED:
            locked.account_status = CitizenProfile.AccountStatus.PENDING
        locked.save(
            update_fields=["identity_verification_status", "account_status", "updated_at"]
        )

        IdentityVerificationReview.objects.create(
            citizen=locked,
            provider_name="manual_admin",
            decision=decision,
            reviewer=reviewer,
            rejection_reason=rejection_reason.strip() if decision == "REJECTED" else "",
        )

        AuthAuditLog.objects.create(
            citizen=locked,
            event_type="ADMIN_IDENTITY_REVIEW",
            ip_address=ip_address,
            success=True,
            metadata={"decision": decision, "reviewer_id": reviewer.id},
        )
    return locked
