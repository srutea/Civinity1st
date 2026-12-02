from django.urls import path

from .views import NearbyNewsView, NewsDetailView, NewsFeedView, SubmitNewsView

urlpatterns = [
    path("", NewsFeedView.as_view(), name="news-list"),
    path("feed/", NewsFeedView.as_view(), name="news-feed"),
    path("nearby/", NearbyNewsView.as_view(), name="news-nearby"),
    path("submit/", SubmitNewsView.as_view(), name="news-submit"),
    path("<uuid:news_id>/", NewsDetailView.as_view(), name="news-detail"),
]
