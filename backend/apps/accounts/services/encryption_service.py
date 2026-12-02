import base64
import hashlib
import hmac

from cryptography.fernet import Fernet
from django.conf import settings


def _get_fernet() -> Fernet:
    """Derive a valid 32-byte URL-safe Fernet key from IDENTITY_ENCRYPTION_KEY."""
    raw_key = getattr(settings, "IDENTITY_ENCRYPTION_KEY", "").encode("utf-8")
    digest = hashlib.sha256(raw_key).digest()
    fernet_key = base64.urlsafe_b64encode(digest)
    return Fernet(fernet_key)


def normalize_identity_number(identity_type: str, raw_number: str) -> str:
    """Normalize an identity number without logging or mutating valid characters."""
    cleaned = raw_number.strip()
    if identity_type == "BIRTH_CERTIFICATE":
        return cleaned.upper()
    return cleaned


def encrypt_identity_number(raw_number: str) -> str:
    """Encrypt a normalized identity number with Fernet authenticated encryption."""
    token = _get_fernet().encrypt(raw_number.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_identity_number(encrypted_token: str) -> str:
    """Decrypt an identity number. Restricted to authorized verification workflows."""
    plaintext = _get_fernet().decrypt(encrypted_token.encode("utf-8"))
    return plaintext.decode("utf-8")


def compute_identity_lookup_hash(identity_type: str, normalized_number: str) -> str:
    """Compute a keyed HMAC-SHA256 digest for duplicate detection & passwordless lookup."""
    key = getattr(settings, "IDENTITY_HMAC_KEY", "").encode("utf-8")
    message = f"{identity_type}:{normalized_number}".encode("utf-8")
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def mask_identity(last4: str, total_length: int = 10) -> str:
    stars = "*" * max(min(total_length - 4, 8), 4)
    return f"{stars}{last4}"


def mask_phone(phone_number: str) -> str:
    cleaned = phone_number.strip()
    if len(cleaned) <= 4:
        return "****"
    return f"{'*' * 6}{cleaned[-4:]}"
