from django.contrib import admin

from .models import NewsItem


@admin.register(NewsItem)
class NewsItemAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "event_location_label",
        "official_verification_status",
        "ai_verdict",
        "verification_radius_meters",
        "is_breaking",
        "created_at",
    )
    list_filter = ("category", "official_verification_status", "ai_verdict", "is_breaking")
    search_fields = ("title", "summary", "event_location_label")
