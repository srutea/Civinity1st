from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.locations.models import BangladeshArea, CitizenLocationState
from apps.locations.serializers import BangladeshAreaSerializer
from apps.locations.services.geo_service import (
    bucket_accuracy,
    ensure_default_bangladesh_areas,
    find_nearest_area,
    get_active_location_policy,
    validate_coordinates,
    validate_location_freshness,
)
from apps.reports.models import NewsItem
from apps.reports.serializers import NewsItemListSerializer
from apps.reports.services.feed_service import query_location_news_feed
from apps.verification.services.location_verification_service import (
    LocationBasedVerificationService,
    LocationVerificationError,
)


class BangladeshAreaListView(APIView):
    """Public directory of Bangladesh divisions, districts, and upazilas for exploration."""

    permission_classes = [AllowAny]

    def get(self, request):
        ensure_default_bangladesh_areas()
        qs = BangladeshArea.objects.select_related("parent").all()

        level = request.query_params.get("level")
        if level:
            qs = qs.filter(level=level.upper())

        parent_id = request.query_params.get("parent_id")
        if parent_id:
            qs = qs.filter(parent_id=parent_id)

        query = request.query_params.get("q", "").strip()
        if query:
            qs = qs.filter(
                Q(name_en__icontains=query)
                | Q(name_bn__icontains=query)
                | Q(parent__name_en__icontains=query)
            )

        policy = get_active_location_policy()
        return Response(
            {
                "success": True,
                "areas": BangladeshAreaSerializer(qs, many=True).data,
                "policy": {
                    "default_discovery_radius_km": policy.default_discovery_radius_km,
                    "verification_radius_meters": policy.verification_radius_meters,
                    "max_accuracy_meters": policy.max_accuracy_meters,
                },
            },
            status=status.HTTP_200_OK,
        )


class ResolveLocationAreaView(APIView):
    """Ephemerally resolves nearest Bangladesh area from GPS without storing coordinates."""

    permission_classes = [AllowAny]

    def get(self, request):
        ensure_default_bangladesh_areas()
        try:
            lat = float(request.query_params.get("lat", ""))
            lng = float(request.query_params.get("lng", ""))
            lat, lng = validate_coordinates(lat, lng)
        except (TypeError, ValueError):
            return Response(
                {
                    "success": False,
                    "code": "INVALID_COORDINATES",
                    "message": "Valid latitude and longitude query parameters are required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        area = find_nearest_area(lat, lng)
        return Response(
            {
                "success": True,
                "area": BangladeshAreaSerializer(area).data if area else None,
            },
            status=status.HTTP_200_OK,
        )


class LocationUpdateView(APIView):
    """Validate foreground GPS & store only coarse resolved area and accuracy bucket."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        profile = getattr(request.user, "citizen_profile", None)
        if not profile:
            return Response(
                {"success": False, "code": "NOT_FOUND", "message": "Citizen profile required."},
                status=status.HTTP_404_NOT_FOUND,
            )

        ensure_default_bangladesh_areas()
        try:
            lat = float(request.data.get("latitude", ""))
            lng = float(request.data.get("longitude", ""))
            acc = float(request.data.get("accuracy_meters", request.data.get("accuracy", 50)))
            lat, lng = validate_coordinates(lat, lng)
            if acc < 0:
                raise ValueError("Negative GPS accuracy.")
            captured_at = validate_location_freshness(request.data.get("timestamp"))
        except (TypeError, ValueError) as exc:
            return Response(
                {
                    "success": False,
                    "code": "INVALID_LOCATION",
                    "message": str(exc) or "Invalid foreground location payload.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        policy = get_active_location_policy()
        if acc > policy.max_accuracy_meters:
            return Response(
                {
                    "success": False,
                    "code": "LOW_ACCURACY",
                    "message": (
                        f"GPS accuracy ({int(acc)}m) exceeds policy threshold "
                        f"({policy.max_accuracy_meters}m)."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        nearest = find_nearest_area(lat, lng)
        state, _ = CitizenLocationState.objects.get_or_create(citizen=profile)
        state.permission_status = CitizenLocationState.PermissionStatus.GRANTED
        state.resolved_area = nearest
        state.accuracy_bucket = bucket_accuracy(acc)
        state.location_updated_at = captured_at or timezone.now()
        state.save()

        return Response(
            {
                "success": True,
                "location": {
                    "permission_status": state.permission_status,
                    "resolved_area": BangladeshAreaSerializer(nearest).data if nearest else None,
                    "accuracy_bucket": state.accuracy_bucket,
                    "location_updated_at": state.location_updated_at.isoformat(),
                },
            },
            status=status.HTTP_200_OK,
        )


class CurrentLocationView(APIView):
    """Return latest stored coarse location state (never raw GPS history)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = getattr(request.user, "citizen_profile", None)
        if not profile:
            return Response(
                {"success": False, "code": "NOT_FOUND", "message": "Citizen profile required."},
                status=status.HTTP_404_NOT_FOUND,
            )

        state = (
            CitizenLocationState.objects.select_related("resolved_area", "resolved_area__parent")
            .filter(citizen=profile)
            .first()
        )
        if not state:
            return Response(
                {
                    "success": True,
                    "location": {
                        "permission_status": CitizenLocationState.PermissionStatus.UNKNOWN,
                        "resolved_area": None,
                        "accuracy_bucket": "",
                        "location_updated_at": None,
                    },
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": True,
                "location": {
                    "permission_status": state.permission_status,
                    "resolved_area": (
                        BangladeshAreaSerializer(state.resolved_area).data
                        if state.resolved_area
                        else None
                    ),
                    "accuracy_bucket": state.accuracy_bucket,
                    "location_updated_at": (
                        state.location_updated_at.isoformat()
                        if state.location_updated_at
                        else None
                    ),
                },
            },
            status=status.HTTP_200_OK,
        )


class PermissionStatusView(APIView):
    """Save foreground location permission state without treating it as proof of location."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        profile = getattr(request.user, "citizen_profile", None)
        if not profile:
            return Response(
                {"success": False, "code": "NOT_FOUND", "message": "Citizen profile required."},
                status=status.HTTP_404_NOT_FOUND,
            )

        raw_status = str(request.data.get("status", "")).strip().upper()
        if raw_status not in CitizenLocationState.PermissionStatus.values:
            return Response(
                {
                    "success": False,
                    "code": "VALIDATION_ERROR",
                    "message": "Status must be GRANTED, DENIED, or UNAVAILABLE.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        state, _ = CitizenLocationState.objects.get_or_create(citizen=profile)
        state.permission_status = raw_status
        state.save(update_fields=["permission_status", "updated_at"])

        return Response(
            {
                "success": True,
                "permission_status": state.permission_status,
            },
            status=status.HTTP_200_OK,
        )


class LocationNearbyNewsView(APIView):
    """Retrieve nearby news events around provided GPS coordinates."""

    permission_classes = [AllowAny]

    def get(self, request):
        try:
            lat = float(request.query_params.get("lat", ""))
            lng = float(request.query_params.get("lng", ""))
            lat, lng = validate_coordinates(lat, lng)
        except (TypeError, ValueError):
            return Response(
                {
                    "success": False,
                    "code": "INVALID_COORDINATES",
                    "message": "Valid lat and lng query parameters are required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        policy = get_active_location_policy()
        raw_radius = request.query_params.get("radius_km")
        try:
            radius_km = float(raw_radius) if raw_radius else float(policy.default_discovery_radius_km)
        except ValueError:
            radius_km = float(policy.default_discovery_radius_km)

        pairs = query_location_news_feed(latitude=lat, longitude=lng, radius_km=radius_km)
        items = [pair[0] for pair in pairs]
        distance_map = {pair[0].id: pair[1] for pair in pairs}

        serializer = NewsItemListSerializer(
            items,
            many=True,
            context={"request": request, "distance_map": distance_map},
        )
        return Response(
            {
                "success": True,
                "count": len(items),
                "radius_km": radius_km,
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class LocationVerificationEligibilityView(APIView):
    """Unified backend eligibility check sharing policy with News Verification."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        news_id = request.data.get("news_id")
        news = NewsItem.objects.filter(id=news_id).first() if news_id else None
        if not news:
            return Response(
                {"success": False, "code": "NOT_FOUND", "message": "News item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            lat = float(request.data.get("latitude", ""))
            lng = float(request.data.get("longitude", ""))
            acc = float(request.data.get("accuracy_meters", request.data.get("accuracy", -1)))
            timestamp_val = request.data.get("timestamp")
            validate_location_freshness(timestamp_val)
        except (TypeError, ValueError) as exc:
            return Response(
                {
                    "success": False,
                    "code": "INVALID_LOCATION",
                    "message": str(exc) or "Valid fresh GPS coordinates and accuracy required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        citizen = getattr(request.user, "citizen_profile", None)
        try:
            report = LocationBasedVerificationService.check_eligibility(
                citizen=citizen,
                news=news,
                latitude=lat,
                longitude=lng,
                accuracy_meters=acc,
            )
        except LocationVerificationError as exc:
            return Response(
                {"success": False, "code": exc.code, "message": exc.message},
                status=exc.status_code,
            )

        return Response(
            {
                "success": True,
                "eligible": report.eligible,
                "reason_code": report.reason_code,
                "reason": report.message,
                "message": report.message,
                "distance": report.distance_meters,
                "allowed_radius": report.required_radius_meters,
                "required_radius_meters": report.required_radius_meters,
                "max_accuracy_meters": report.max_accuracy_meters,
                "distance_bucket": report.distance_bucket,
                "already_submitted": report.already_submitted,
                "event_location_label": report.event_location_label,
            },
            status=status.HTTP_200_OK,
        )


class LocationSettingsView(APIView):
    """Return non-sensitive location policy & foreground permission guidance."""

    permission_classes = [AllowAny]

    def get(self, request):
        policy = get_active_location_policy()
        return Response(
            {
                "success": True,
                "settings": {
                    "default_discovery_radius_km": policy.default_discovery_radius_km,
                    "verification_radius_meters": policy.verification_radius_meters,
                    "max_accuracy_meters": policy.max_accuracy_meters,
                    "max_location_age_seconds": policy.max_location_age_seconds,
                    "foreground_only": True,
                    "background_tracking_enabled": False,
                    "permission_guidance": (
                        "Civinity uses foreground GPS only when you refresh nearby news or tap "
                        "Verify This News. You can decline GPS and browse any Bangladesh district manually."
                    ),
                },
            },
            status=status.HTTP_200_OK,
        )
