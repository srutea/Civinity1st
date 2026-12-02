from django.urls import path

from .views import (
    CheckVerificationEligibilityView,
    SubmitEvidenceView,
    SubmitLocationVerificationView,
    VerificationSummaryView,
)

urlpatterns = [
    path(
        "<uuid:news_id>/verification-eligibility/",
        CheckVerificationEligibilityView.as_view(),
        name="news-verification-eligibility",
    ),
    path(
        "<uuid:news_id>/check-eligibility/",
        CheckVerificationEligibilityView.as_view(),
        name="news-check-eligibility",
    ),
    path(
        "<uuid:news_id>/verify/",
        SubmitLocationVerificationView.as_view(),
        name="news-verify-submit",
    ),
    path(
        "<uuid:news_id>/evidence/",
        SubmitEvidenceView.as_view(),
        name="news-evidence-submit",
    ),
    path(
        "<uuid:news_id>/verification-summary/",
        VerificationSummaryView.as_view(),
        name="news-verification-summary",
    ),
]
