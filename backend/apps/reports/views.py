import os

from django.conf import settings
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsActiveVerifiedCitizen
from apps.ai_engine.base import AnalysisRequest
from apps.ai_engine.registry import get_ai_provider
from apps.locations.services.geo_service import (
    calculate_distance_meters,
    find_nearest_area,
    get_active_location_policy,
    validate_coordinates,
)
from apps.reports.models import NewsItem
from apps.reports.serializers import (
    NewsItemDetailSerializer,
    NewsItemListSerializer,
    SubmitNewsSerializer,
)
from apps.reports.services.feed_service import (
    ensure_seed_news_if_empty,
    query_location_news_feed,
)

ALLOWED_MEDIA_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".pdf"}


def _validate_uploaded_media(upload):
    if not upload:
        return None, ""
    max_bytes = getattr(settings, "MAX_UPLOAD_SIZE_BYTES", 10 * 1024 * 1024)
    if upload.size > max_bytes:
        raise ValueError(f"Uploaded file exceeds max allowed size ({max_bytes // (1024 * 1024)} MB).")
    ext = os.path.splitext(upload.name or "")[1].lower()
    if ext not in ALLOWED_MEDIA_EXTENSIONS:
        raise ValueError(
            "Unsupported file type. Allowed: .jpg, .jpeg, .png, .webp, .mp4, .pdf."
        )
    media_type = "VIDEO" if ext == ".mp4" else "DOCUMENT" if ext == ".pdf" else "IMAGE"
    return upload, media_type


class NewsFeedView(APIView):
    """Location-based news discovery endpoint with pagination; never stores citizen GPS."""

    permission_classes = [AllowAny]

    def get(self, request):
        lat_raw = request.query_params.get("lat")
        lng_raw = request.query_params.get("lng")
        area_raw = request.query_params.get("area_id")
        radius_raw = request.query_params.get("radius_km")
        category = request.query_params.get("category")
        status_filter = request.query_params.get("status")
        query = request.query_params.get("q", "").strip()

        lat: float | None = None
        lng: float | None = None
        if lat_raw is not None and lng_raw is not None and lat_raw != "" and lng_raw != "":
            try:
                lat, lng = validate_coordinates(float(lat_raw), float(lng_raw))
            except (TypeError, ValueError):
                return Response(
                    {
                        "success": False,
                        "code": "INVALID_COORDINATES",
                        "message": "Invalid latitude or longitude query parameter.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        area_id: int | None = None
        if area_raw:
            try:
                area_id = int(area_raw)
            except ValueError:
                return Response(
                    {"success": False, "code": "INVALID_AREA", "message": "Invalid area_id."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        radius_km: float | None = None
        if radius_raw:
            try:
                radius_km = float(radius_raw)
            except ValueError:
                radius_km = None

        pairs = query_location_news_feed(
            latitude=lat,
            longitude=lng,
            area_id=area_id,
            radius_km=radius_km,
            category=category,
            status_filter=status_filter,
            query=query,
        )

        # Optional pagination
        page_raw = request.query_params.get("page")
        page_size_raw = request.query_params.get("page_size")
        total_count = len(pairs)
        page = 1
        page_size = total_count or 20
        if page_raw or page_size_raw:
            try:
                page = max(int(page_raw or 1), 1)
                page_size = min(max(int(page_size_raw or 20), 1), 100)
            except ValueError:
                page, page_size = 1, 20
            start = (page - 1) * page_size
            pairs = pairs[start : start + page_size]

        items = [pair[0] for pair in pairs]
        distance_map = {pair[0].id: pair[1] for pair in pairs}
        policy = get_active_location_policy()

        serializer = NewsItemListSerializer(
            items,
            many=True,
            context={"request": request, "distance_map": distance_map},
        )
        return Response(
            {
                "success": True,
                "count": total_count,
                "page": page,
                "page_size": page_size,
                "policy": {
                    "default_discovery_radius_km": policy.default_discovery_radius_km,
                    "verification_radius_meters": policy.verification_radius_meters,
                    "max_accuracy_meters": policy.max_accuracy_meters,
                },
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class NearbyNewsView(APIView):
    """Retrieve news events around the citizen's current coordinates with configurable radius."""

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
            radius_km = (
                float(raw_radius) if raw_radius else float(policy.default_discovery_radius_km)
            )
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


class SubmitNewsView(APIView):
    """Allow verified citizens to submit local news reports with optional validated media."""

    permission_classes = [IsActiveVerifiedCitizen]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request):
        profile = getattr(request.user, "citizen_profile", None)
        if not profile:
            return Response(
                {"success": False, "code": "UNVERIFIED_CITIZEN", "message": "Verified citizen required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = SubmitNewsSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid news submission fields.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        try:
            ev_lat, ev_lng = validate_coordinates(data["event_latitude"], data["event_longitude"])
            media_file, media_type = _validate_uploaded_media(request.FILES.get("media"))
        except ValueError as exc:
            return Response(
                {"success": False, "code": "VALIDATION_ERROR", "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        policy = get_active_location_policy()
        nearest_area = find_nearest_area(ev_lat, ev_lng)
        body_text = data["description"].strip()
        summary_text = body_text[:310] + ("..." if len(body_text) > 310 else "")

        # Query replaceable AI adapter without blocking or fabricating verdicts
        ai_verdict = NewsItem.AIVerdict.PENDING
        ai_confidence = 0.0
        ai_summary = "AI analysis queued; awaiting verification signals."
        try:
            provider = get_ai_provider()
            if provider.is_configured():
                ai_res = provider.analyze_report(
                    AnalysisRequest(
                        title=data["title"].strip(),
                        description=body_text,
                        location_label=data["event_location_label"].strip(),
                        source_url=data.get("source_url", ""),
                    )
                )
                verdict_map = {
                    "likely_true": NewsItem.AIVerdict.LIKELY_ACCURATE,
                    "misleading": NewsItem.AIVerdict.MISLEADING_SIGNALS,
                    "false": NewsItem.AIVerdict.MISLEADING_SIGNALS,
                    "unverifiable": NewsItem.AIVerdict.UNVERIFIABLE,
                }
                ai_verdict = verdict_map.get(ai_res.verdict, NewsItem.AIVerdict.PENDING)
                ai_confidence = ai_res.confidence
                ai_summary = ai_res.summary
        except Exception:
            pass

        item = NewsItem.objects.create(
            author=profile,
            title=data["title"].strip(),
            summary=summary_text,
            body=body_text,
            category=data["category"],
            event_latitude=ev_lat,
            event_longitude=ev_lng,
            event_location_label=data["event_location_label"].strip(),
            area=nearest_area,
            verification_radius_meters=policy.verification_radius_meters,
            official_verification_status=NewsItem.OfficialStatus.NEW,
            ai_verdict=ai_verdict,
            ai_confidence=ai_confidence,
            ai_summary=ai_summary,
            source_name="Citizen Report",
            source_url=data.get("source_url", ""),
            media_file=media_file,
            media_type=media_type,
        )

        detail = NewsItemDetailSerializer(item, context={"request": request, "distance_map": {}})
        return Response(
            {
                "success": True,
                "message": "News submitted for local & AI verification.",
                "news": detail.data,
            },
            status=status.HTTP_201_CREATED,
        )


class NewsDetailView(APIView):
    """Retrieve a single news item with AI analysis, evidence, and verification summary."""

    permission_classes = [AllowAny]

    def get(self, request, news_id):
        ensure_seed_news_if_empty()
        news = (
            NewsItem.objects.select_related("area", "area__parent")
            .filter(id=news_id)
            .first()
        )
        if not news:
            return Response(
                {"success": False, "code": "NOT_FOUND", "message": "News item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        distance_map = {}
        lat_raw = request.query_params.get("lat")
        lng_raw = request.query_params.get("lng")
        if lat_raw and lng_raw:
            try:
                lat, lng = validate_coordinates(float(lat_raw), float(lng_raw))
                distance_map[news.id] = calculate_distance_meters(
                    lat, lng, news.event_latitude, news.event_longitude
                )
            except (TypeError, ValueError):
                pass

        serializer = NewsItemDetailSerializer(
            news,
            context={"request": request, "distance_map": distance_map},
        )
        return Response({"success": True, "news": serializer.data}, status=status.HTTP_200_OK)
