from django.urls import path

from .views import (
    CurrentLocationView,
    LocationNearbyNewsView,
    LocationSettingsView,
    LocationUpdateView,
    LocationVerificationEligibilityView,
    PermissionStatusView,
)

urlpatterns = [
    path("update/", LocationUpdateView.as_view(), name="location-update"),
    path("current/", CurrentLocationView.as_view(), name="location-current"),
    path("permission-status/", PermissionStatusView.as_view(), name="location-permission"),
    path("nearby-news/", LocationNearbyNewsView.as_view(), name="location-nearby-news"),
    path(
        "verification-eligibility/",
        LocationVerificationEligibilityView.as_view(),
        name="location-verification-eligibility",
    ),
    path("settings/", LocationSettingsView.as_view(), name="location-settings"),
]
