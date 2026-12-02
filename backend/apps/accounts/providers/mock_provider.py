import logging
from threading import Lock

from django.conf import settings

from apps.accounts.models import CitizenProfile
from apps.accounts.services.encryption_service import mask_phone

from .base import VerificationDecision

logger = logging.getLogger("accounts.providers")

_OTP_CAPTURE_LOCK = Lock()
_LAST_MOCK_OTPS: dict[str, str] = {}


def pop_last_mock_otp(phone_number: str) -> str | None:
    """Test-only helper for automated tests; never exposed in production API responses."""
    with _OTP_CAPTURE_LOCK:
        return _LAST_MOCK_OTPS.pop(phone_number, None)


def get_last_mock_otp(phone_number: str) -> str | None:
    with _OTP_CAPTURE_LOCK:
        return _LAST_MOCK_OTPS.get(phone_number)


class MockSMSProvider:
    """Development SMS provider that logs only masked phone numbers in production."""

    name = "mock_sms"

    def send_otp(self, phone_number: str, otp: str, purpose: str) -> None:
        with _OTP_CAPTURE_LOCK:
            _LAST_MOCK_OTPS[phone_number] = otp
        masked = mask_phone(phone_number)
        logger.info(
            "OTP dispatched via %s for purpose=%s phone=%s",
            self.name,
            purpose,
            masked,
        )
        if getattr(settings, "DEBUG", False):
            print(f"[DEV SMS] purpose={purpose} phone={masked} otp={otp}", flush=True)


class ManualAdminReviewProvider:
    """Default production workflow when no authorized external govt API exists."""

    name = "manual_admin"

    def evaluate(self, citizen: CitizenProfile) -> VerificationDecision:
        return VerificationDecision(
            status=CitizenProfile.IdentityVerificationStatus.PENDING,
            reason="Queued for authorized manual identity review.",
        )


class ExternalVerificationProvider:
    """Placeholder adapter for an authorized external identity verification integration."""

    name = "external_authorized"

    def evaluate(self, citizen: CitizenProfile) -> VerificationDecision:
        # Never fabricate a connection to Bangladesh EC or Birth Registration databases.
        return VerificationDecision(
            status=CitizenProfile.IdentityVerificationStatus.PENDING,
            reason="External verification provider is not configured; queued for review.",
        )


class MockIdentityVerificationProvider:
    """Development verification provider that keeps PENDING unless test rule matches."""

    name = "mock_verification"

    def evaluate(self, citizen: CitizenProfile) -> VerificationDecision:
        return VerificationDecision(
            status=CitizenProfile.IdentityVerificationStatus.PENDING,
            reason="Development mock verification keeps identity pending until reviewed.",
        )
