from rest_framework.permissions import BasePermission

from .models import CitizenProfile


class IsActiveVerifiedCitizen(BasePermission):
    """Allow access only to authenticated citizens whose account is ACTIVE and VERIFIED."""

    message = "Active, identity-verified citizen account required."

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        profile = getattr(user, "citizen_profile", None)
        if profile is None:
            return bool(user.is_staff)
        return (
            profile.phone_verified
            and profile.identity_verification_status
            == CitizenProfile.IdentityVerificationStatus.VERIFIED
            and profile.account_status == CitizenProfile.AccountStatus.ACTIVE
        )


class IsVerificationStaff(BasePermission):
    """Restrict identity document review endpoints strictly to authorized verification staff."""

    message = "Authorized verification personnel permissions required."

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return bool(
            user.is_superuser
            or user.is_staff
            or user.has_perm("accounts.change_citizenprofile")
        )
