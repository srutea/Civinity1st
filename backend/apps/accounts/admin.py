from django.contrib import admin

from .models import AuthAuditLog, CitizenProfile, IdentityVerificationReview, OTPChallenge


@admin.register(CitizenProfile)
class CitizenProfileAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "full_name",
        "identity_type",
        "identity_last4",
        "phone_verified",
        "identity_verification_status",
        "account_status",
        "created_at",
    )
    list_filter = (
        "identity_type",
        "phone_verified",
        "identity_verification_status",
        "account_status",
    )
    readonly_fields = (
        "registration_reference",
        "identity_number_encrypted",
        "identity_number_lookup_hash",
        "created_at",
        "updated_at",
    )


@admin.register(IdentityVerificationReview)
class IdentityVerificationReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "citizen", "provider_name", "decision", "reviewer", "reviewed_at")
    list_filter = ("provider_name", "decision")
    readonly_fields = ("reviewed_at",)


@admin.register(AuthAuditLog)
class AuthAuditLogAdmin(admin.ModelAdmin):
    list_display = ("id", "event_type", "citizen", "ip_address", "success", "created_at")
    list_filter = ("event_type", "success")
    readonly_fields = ("created_at",)


admin.site.register(OTPChallenge)
