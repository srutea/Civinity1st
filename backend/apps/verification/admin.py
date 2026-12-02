from django.contrib import admin

from .models import NewsVerificationResponse, VerificationActivityLog


@admin.register(NewsVerificationResponse)
class NewsVerificationResponseAdmin(admin.ModelAdmin):
    list_display = (
        "news",
        "citizen",
        "response_type",
        "eligibility_result",
        "distance_bucket",
        "verified_at",
    )
    list_filter = ("response_type", "eligibility_result", "distance_bucket")
    readonly_fields = ("verified_at",)


@admin.register(VerificationActivityLog)
class VerificationActivityLogAdmin(admin.ModelAdmin):
    list_display = ("action", "eligibility_result", "news", "citizen", "created_at")
    list_filter = ("action", "eligibility_result")
