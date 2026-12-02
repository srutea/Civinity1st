from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class VerificationDecision:
    """Result returned by an identity verification provider."""

    status: str  # PENDING | VERIFIED | REJECTED
    reason: str = ""


class SMSProvider(Protocol):
    """Replaceable SMS delivery interface for OTP codes."""

    name: str

    def send_otp(self, phone_number: str, otp: str, purpose: str) -> None:
        ...


class IdentityVerificationProvider(Protocol):
    """Replaceable identity verification interface."""

    name: str

    def evaluate(self, citizen) -> VerificationDecision:
        ...
