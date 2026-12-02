from django.urls import path

from .views import BangladeshAreaListView, ResolveLocationAreaView

urlpatterns = [
    path("areas/", BangladeshAreaListView.as_view(), name="locations-areas"),
    path("resolve/", ResolveLocationAreaView.as_view(), name="locations-resolve"),
]
