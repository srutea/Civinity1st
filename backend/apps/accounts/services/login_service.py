from django.conf import settings
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import AuthAuditLog, CitizenProfile, OTPChallenge

from .encryption_service import (
    compute_identity_lookup_hash,
    mask_identity,
    mask_phone,
    normalize_identity_number,
)
from .identity_service import validate_identity_number
from .otp_service import issue_otp, verify_otp_challenge
from .rate_limit_service import enforce_rate_limit


class LoginDomainError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 403) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def initiate_passwordless_login(
    identity_type: str,
    raw_identity_number: str,
    ip_address: str | None = None,
) -> tuple[OTPChallenge, str]:
    """Validate identity eligibility and dispatch login OTP without password."""
    if ip_address:
        enforce_rate_limit("login_ip", ip_address, limit=20, window_seconds=900)

    normalized_id = validate_identity_number(identity_type, raw_identity_number)
    lookup_hash = compute_identity_lookup_hash(identity_type, normalized_id)
    enforce_rate_limit("login_id", lookup_hash, limit=10, window_seconds=900)

    citizen = CitizenProfile.objects.filter(
        identity_number_lookup_hash=lookup_hash
    ).first()

    if not citizen:
        AuthAuditLog.objects.create(
            event_type="LOGIN_INITIATE_NOT_FOUND",
            ip_address=ip_address,
            success=False,
            metadata={"identity_type": identity_type},
        )
        raise LoginDomainError(
            "ACCOUNT_NOT_FOUND",
            "No eligible citizen account matched those identity details.",
            status_code=404,
        )

    if citizen.account_status == CitizenProfile.AccountStatus.SUSPENDED:
        AuthAuditLog.objects.create(
            citizen=citizen,
            event_type="LOGIN_BLOCKED_SUSPENDED",
            ip_address=ip_address,
            success=False,
        )
        raise LoginDomainError(
            "ACCOUNT_SUSPENDED",
            "This account is currently suspended. Contact support.",
            status_code=403,
        )

    if not citizen.phone_verified:
        AuthAuditLog.objects.create(
            citizen=citizen,
            event_type="LOGIN_BLOCKED_UNVERIFIED_PHONE",
            ip_address=ip_address,
            success=False,
        )
        raise LoginDomainError(
            "IDENTITY_NOT_VERIFIED",
            "Phone and identity verification must be completed before login.",
            status_code=403,
        )

    if citizen.identity_verification_status == CitizenProfile.IdentityVerificationStatus.PENDING:
        AuthAuditLog.objects.create(
            citizen=citizen,
            event_type="LOGIN_BLOCKED_PENDING_IDENTITY",
            ip_address=ip_address,
            success=False,
        )
        raise LoginDomainError(
            "ACCOUNT_PENDING",
            "Your identity verification is currently awaiting review.",
            status_code=403,
        )

    if citizen.identity_verification_status == CitizenProfile.IdentityVerificationStatus.REJECTED:
        AuthAuditLog.objects.create(
            citizen=citizen,
            event_type="LOGIN_BLOCKED_REJECTED_IDENTITY",
            ip_address=ip_address,
            success=False,
        )
        raise LoginDomainError(
            "ACCOUNT_REJECTED",
            "This account cannot sign in because identity verification could not be completed.",
            status_code=403,
        )

    if citizen.account_status != CitizenProfile.AccountStatus.ACTIVE:
        raise LoginDomainError(
            "ACCOUNT_NOT_ACTIVE",
            "This account is not eligible for sign-in.",
            status_code=403,
        )

    challenge = issue_otp(citizen, OTPChallenge.Purpose.LOGIN, ip_address=ip_address)
    return challenge, mask_phone(citizen.phone_number)


def verify_login_otp(
    login_reference: str,
    otp_code: str,
    ip_address: str | None = None,
) -> dict:
    """Verify login OTP, check active status again, and issue JWT tokens."""
    challenges = OTPChallenge.objects.filter(
        reference=login_reference,
        purpose=OTPChallenge.Purpose.LOGIN,
    )
    challenge = verify_otp_challenge(
        challenges,
        otp_code,
        ip_address=ip_address,
        reference_key=str(login_reference),
    )

    citizen = challenge.citizen
    if (
        citizen.account_status != CitizenProfile.AccountStatus.ACTIVE
        or citizen.identity_verification_status != CitizenProfile.IdentityVerificationStatus.VERIFIED
        or not citizen.phone_verified
    ):
        raise LoginDomainError(
            "ACCOUNT_NOT_ELIGIBLE",
            "This account is no longer eligible for sign-in.",
            status_code=403,
        )

    refresh = RefreshToken.for_user(citizen.user)
    AuthAuditLog.objects.create(
        citizen=citizen,
        event_type="LOGIN_SUCCESS",
        ip_address=ip_address,
        success=True,
    )

    return {
        "success": True,
        "message": "Login successful",
        "user": {
            "id": citizen.user_id,
            "full_name": citizen.full_name,
            "profession": citizen.profession,
            "institution_name": citizen.institution_name,
            "identity_type": citizen.identity_type,
            "identity_masked": mask_identity(citizen.identity_last4, citizen.identity_length),
            "masked_phone": mask_phone(citizen.phone_number),
            "verification_status": citizen.identity_verification_status,
            "account_status": citizen.account_status,
        },
        "tokens": {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        },
    }


def resend_otp_by_reference(
    reference: str,
    ip_address: str | None = None,
) -> tuple[OTPChallenge, str]:
    """Resend OTP for either registration_reference or login_reference."""
    # Check if reference belongs to a login OTPChallenge first
    login_challenge = OTPChallenge.objects.filter(
        reference=reference,
        purpose=OTPChallenge.Purpose.LOGIN,
    ).select_related("citizen").first()

    if login_challenge:
        citizen = login_challenge.citizen
        new_challenge = issue_otp(
            citizen,
            OTPChallenge.Purpose.LOGIN,
            ip_address=ip_address,
            enforce_cooldown=True,
            reference=login_challenge.reference,
        )
        return new_challenge, mask_phone(citizen.phone_number)

    # Otherwise check registration_reference on CitizenProfile
    citizen = CitizenProfile.objects.filter(registration_reference=reference).first()
    if citizen:
        new_challenge = issue_otp(
            citizen,
            OTPChallenge.Purpose.REGISTRATION,
            ip_address=ip_address,
            enforce_cooldown=True,
        )
        return new_challenge, mask_phone(citizen.phone_number)

    raise LoginDomainError(
        "INVALID_REFERENCE",
        "Verification reference is invalid or expired.",
        status_code=404,
    )
