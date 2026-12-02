from django.contrib import admin

from .models import BangladeshArea, LocationPolicy


@admin.register(BangladeshArea)
class BangladeshAreaAdmin(admin.ModelAdmin):
    list_display = ("name_en", "name_bn", "level", "parent", "pcode", "default_radius_km")
    list_filter = ("level",)
    search_fields = ("name_en", "name_bn", "pcode")


@admin.register(LocationPolicy)
class LocationPolicyAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "verification_radius_meters",
        "max_accuracy_meters",
        "default_discovery_radius_km",
        "is_active",
        "updated_at",
    )
