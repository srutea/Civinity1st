from rest_framework import serializers

from apps.accounts.models import CitizenProfile
from apps.accounts.services.encryption_service import mask_identity, mask_phone


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(min_length=2, max_length=100)
    identity_type = serializers.ChoiceField(choices=CitizenProfile.IdentityType.choices)
    identity_number = serializers.CharField(max_length=32)
    phone_number = serializers.CharField(max_length=20)
    profession = serializers.ChoiceField(choices=CitizenProfile.Profession.choices)
    institution_name = serializers.CharField(
        max_length=120, required=False, allow_blank=True, default=""
    )


class RegistrationSendOtpSerializer(serializers.Serializer):
    registration_id = serializers.UUIDField()


class RegistrationVerifyOtpSerializer(serializers.Serializer):
    registration_id = serializers.UUIDField()
    otp = serializers.RegexField(
        regex=r"^\d{6}$",
        error_messages={"invalid": "OTP must be 6 digits."},
    )


class UpdateRegistrationPhoneSerializer(serializers.Serializer):
    registration_id = serializers.UUIDField()
    phone_number = serializers.CharField(max_length=20)


class PasswordlessLoginSerializer(serializers.Serializer):
    identity_type = serializers.ChoiceField(choices=CitizenProfile.IdentityType.choices)
    identity_number = serializers.CharField(max_length=32)


class LoginVerifyOtpSerializer(serializers.Serializer):
    login_reference = serializers.UUIDField()
    otp = serializers.RegexField(
        regex=r"^\d{6}$",
        error_messages={"invalid": "OTP must be 6 digits."},
    )


class ResendOtpSerializer(serializers.Serializer):
    reference = serializers.UUIDField()


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class AdminIdentityReviewSerializer(serializers.Serializer):
    registration_id = serializers.UUIDField()
    decision = serializers.ChoiceField(
        choices=CitizenProfile.IdentityVerificationStatus.choices
    )
    rejection_reason = serializers.CharField(
        max_length=500, required=False, allow_blank=True, default=""
    )


class CitizenProfileUpdateSerializer(serializers.Serializer):
    """Permitted profile fields only; identity & verification fields are strictly read-only."""

    full_name = serializers.CharField(min_length=2, max_length=100, required=False)
    profession = serializers.ChoiceField(
        choices=CitizenProfile.Profession.choices, required=False
    )
    institution_name = serializers.CharField(
        max_length=120, required=False, allow_blank=True
    )


class CitizenProfileSummarySerializer(serializers.ModelSerializer):
    """Safe public/self profile summary; never exposes encrypted or hash fields."""

    id = serializers.IntegerField(source="user_id", read_only=True)
    identity_masked = serializers.SerializerMethodField()
    masked_phone = serializers.SerializerMethodField()
    verification_status = serializers.CharField(
        source="identity_verification_status", read_only=True
    )

    class Meta:
        model = CitizenProfile
        fields = (
            "id",
            "full_name",
            "profession",
            "institution_name",
            "identity_type",
            "identity_masked",
            "masked_phone",
            "phone_verified",
            "verification_status",
            "account_status",
        )
        read_only_fields = fields

    def get_identity_masked(self, obj: CitizenProfile) -> str:
        return mask_identity(obj.identity_last4, obj.identity_length)

    def get_masked_phone(self, obj: CitizenProfile) -> str:
        return mask_phone(obj.phone_number)
