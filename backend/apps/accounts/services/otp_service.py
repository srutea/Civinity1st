import hashlib
import hmac
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import AuthAuditLog, CitizenProfile, OTPChallenge
from apps.accounts.providers.mock_provider import MockSMSProvider

from .rate_limit_service import enforce_rate_limit


class OTPError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def get_sms_provider():
    provider_name = getattr(settings, "SMS_PROVIDER", "mock").strip().lower()
    if provider_name == "mock":
        return MockSMSProvider()
    return MockSMSProvider()


def generate_otp_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(otp: str, salt: str) -> str:
    key = getattr(settings, "OTP_HMAC_KEY", "").encode("utf-8")
    return hmac.new(key, f"{salt}:{otp}".encode("utf-8"), hashlib.sha256).hexdigest()


def issue_otp(
    citizen: CitizenProfile,
    purpose: str,
    ip_address: str | None = None,
    enforce_cooldown: bool = False,
    reference=None,
) -> OTPChallenge:
    """Issue a new 6-digit hashed OTP while invalidating prior active OTPs."""
    expiry_seconds = getattr(settings, "OTP_EXPIRY_SECONDS", 300)
    max_attempts = getattr(settings, "OTP_MAX_ATTEMPTS", 5)
    cooldown_seconds = getattr(settings, "OTP_RESEND_COOLDOWN_SECONDS", 60)
    max_resends = getattr(settings, "OTP_MAX_RESENDS", 5)

    enforce_rate_limit("otp_phone", citizen.phone_number, limit=10, window_seconds=900)
    if ip_address:
        enforce_rate_limit("otp_ip", ip_address, limit=25, window_seconds=900)

    now = timezone.now()
    with transaction.atomic():
        latest = (
            OTPChallenge.objects.select_for_update()
            .filter(
                citizen=citizen,
                purpose=purpose,
                is_used=False,
                is_invalidated=False,
            )
            .order_by("-created_at")
            .first()
        )

        next_resend_count = 0
        if latest and enforce_cooldown:
            elapsed = (now - latest.last_sent_at).total_seconds()
            if elapsed < cooldown_seconds:
                remaining = int(cooldown_seconds - elapsed) + 1
                raise OTPError(
                    "RESEND_COOLDOWN",
                    f"Please wait {remaining} seconds before requesting another OTP.",
                    status_code=429,
                )
            if latest.resend_count >= max_resends:
                raise OTPError(
                    "RESEND_LIMIT_EXCEEDED",
                    "Maximum OTP resend limit reached. Try again later.",
                    status_code=429,
                )
            next_resend_count = latest.resend_count + 1

        # Invalidate all prior active challenges for this citizen & purpose
        OTPChallenge.objects.filter(
            citizen=citizen,
            purpose=purpose,
            is_used=False,
            is_invalidated=False,
        ).update(is_invalidated=True)

        otp_code = generate_otp_code()
        salt = secrets.token_hex(16)
        create_kwargs = {
            "citizen": citizen,
            "purpose": purpose,
            "otp_hash": hash_otp(otp_code, salt),
            "salt": salt,
            "max_attempts": max_attempts,
            "resend_count": next_resend_count,
            "expires_at": now + timedelta(seconds=expiry_seconds),
        }
        if reference is not None:
            create_kwargs["reference"] = reference
        challenge = OTPChallenge.objects.create(**create_kwargs)

        AuthAuditLog.objects.create(
            citizen=citizen,
            event_type=f"OTP_ISSUED_{purpose}",
            ip_address=ip_address,
            success=True,
            metadata={"resend_count": next_resend_count},
        )

    get_sms_provider().send_otp(citizen.phone_number, otp_code, purpose)
    return challenge


def verify_otp_challenge(
    challenge_queryset,
    otp_code: str,
    ip_address: str | None = None,
    reference_key: str = "",
) -> OTPChallenge:
    """Transaction-safe OTP verification with attempt limit & expiry enforcement."""
    if ip_address:
        enforce_rate_limit("verify_ip", ip_address, limit=30, window_seconds=900)
    if reference_key:
        enforce_rate_limit("verify_ref", reference_key, limit=10, window_seconds=900)

    now = timezone.now()
    error_to_raise: OTPError | None = None
    verified_challenge: OTPChallenge | None = None

    with transaction.atomic():
        challenge = challenge_queryset.select_for_update().order_by("-created_at").first()
        if not challenge:
            error_to_raise = OTPError(
                "INVALID_OTP", "Invalid or inactive verification challenge.", 400
            )
        elif challenge.is_used or challenge.is_invalidated:
            error_to_raise = OTPError(
                "OTP_EXPIRED", "This OTP is no longer active. Request a new code.", 400
            )
        elif now > challenge.expires_at:
            challenge.is_invalidated = True
            challenge.save(update_fields=["is_invalidated"])
            AuthAuditLog.objects.create(
                citizen=challenge.citizen,
                event_type=f"OTP_EXPIRED_{challenge.purpose}",
                ip_address=ip_address,
                success=False,
            )
            error_to_raise = OTPError(
                "OTP_EXPIRED", "This OTP has expired. Request a new code.", 400
            )
        elif challenge.attempts >= challenge.max_attempts:
            challenge.is_invalidated = True
            challenge.save(update_fields=["is_invalidated"])
            error_to_raise = OTPError(
                "TOO_MANY_ATTEMPTS",
                "Maximum OTP verification attempts exceeded. Request a new code.",
                429,
            )
        else:
            expected_hash = hash_otp(otp_code.strip(), challenge.salt)
            if not hmac.compare_digest(challenge.otp_hash, expected_hash):
                challenge.attempts += 1
                updates = ["attempts"]
                if challenge.attempts >= challenge.max_attempts:
                    challenge.is_invalidated = True
                    updates.append("is_invalidated")
                challenge.save(update_fields=updates)
                AuthAuditLog.objects.create(
                    citizen=challenge.citizen,
                    event_type=f"OTP_INVALID_{challenge.purpose}",
                    ip_address=ip_address,
                    success=False,
                    metadata={"attempts": challenge.attempts},
                )
                if challenge.is_invalidated:
                    error_to_raise = OTPError(
                        "TOO_MANY_ATTEMPTS",
                        "Maximum OTP attempts reached. Please request a new OTP.",
                        429,
                    )
                else:
                    error_to_raise = OTPError(
                        "INVALID_OTP", "Invalid OTP code. Please try again.", 400
                    )
            else:
                challenge.is_used = True
                challenge.save(update_fields=["is_used"])
                AuthAuditLog.objects.create(
                    citizen=challenge.citizen,
                    event_type=f"OTP_VERIFIED_{challenge.purpose}",
                    ip_address=ip_address,
                    success=True,
                )
                verified_challenge = challenge

    if error_to_raise is not None:
        raise error_to_raise
    assert verified_challenge is not None
    return verified_challenge
