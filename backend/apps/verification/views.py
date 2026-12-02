import os

from django.conf import settings
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsActiveVerifiedCitizen
from apps.reports.models import NewsItem
from apps.verification.models import NewsEvidenceAttachment
from apps.verification.serializers import (
    SubmitEvidenceSerializer,
    SubmitLocationVerificationSerializer,
    VerificationEligibilitySerializer,
)
from apps.verification.services.location_verification_service import (
    LocationBasedVerificationService,
    LocationVerificationError,
)

ALLOWED_EVIDENCE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".pdf"}


class CheckVerificationEligibilityView(APIView):
    """Evaluate foreground GPS eligibility for local news verification without storing exact GPS."""

    permission_classes = [AllowAny]

    def post(self, request, news_id):
        news = NewsItem.objects.filter(id=news_id).first()
        if not news:
            return Response(
                {"success": False, "code": "NOT_FOUND", "message": "News item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = VerificationEligibilitySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "code": "INVALID_COORDINATES",
                    "message": "Valid GPS latitude, longitude, and accuracy are required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        citizen = (
            getattr(request.user, "citizen_profile", None)
            if request.user and request.user.is_authenticated
            else None
        )

        try:
            report = LocationBasedVerificationService.check_eligibility(
                citizen=citizen,
                news=news,
                latitude=serializer.validated_data["latitude"],
                longitude=serializer.validated_data["longitude"],
                accuracy_meters=serializer.validated_data["accuracy_meters"],
                timestamp_value=serializer.validated_data.get("timestamp") or None,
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


class SubmitLocationVerificationView(APIView):
    """Submit or update a local citizen verification response with strict backend GPS validation."""

    permission_classes = [IsActiveVerifiedCitizen]

    def post(self, request, news_id):
        return self._handle(request, news_id, allow_update=False)

    def put(self, request, news_id):
        return self._handle(request, news_id, allow_update=True)

    def patch(self, request, news_id):
        return self._handle(request, news_id, allow_update=True)

    def _handle(self, request, news_id, allow_update: bool):
        news = NewsItem.objects.filter(id=news_id).first()
        if not news:
            return Response(
                {"success": False, "code": "NOT_FOUND", "message": "News item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        citizen = getattr(request.user, "citizen_profile", None)
        if not citizen:
            return Response(
                {
                    "success": False,
                    "code": "UNVERIFIED_CITIZEN",
                    "message": "Verified citizen profile required.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = SubmitLocationVerificationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid verification submission payload.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        try:
            record = LocationBasedVerificationService.submit_verification(
                citizen=citizen,
                news=news,
                latitude=data["latitude"],
                longitude=data["longitude"],
                accuracy_meters=data["accuracy_meters"],
                response_type=data["response_type"],
                explanation=data.get("explanation", ""),
                evidence_url=data.get("evidence_url", ""),
                evidence_note=data.get("evidence_note", ""),
                timestamp_value=data.get("timestamp") or None,
                allow_update=allow_update,
            )
        except LocationVerificationError as exc:
            return Response(
                {"success": False, "code": exc.code, "message": exc.message},
                status=exc.status_code,
            )

        summary = LocationBasedVerificationService.build_verification_summary(news)
        return Response(
            {
                "success": True,
                "message": "Your local verification response has been recorded.",
                "verification": {
                    "id": str(record.id),
                    "response_type": record.response_type,
                    "distance_bucket": record.distance_bucket,
                    "verified_at": record.verified_at.isoformat(),
                },
                "verification_summary": summary,
            },
            status=status.HTTP_200_OK if allow_update else status.HTTP_201_CREATED,
        )


class SubmitEvidenceView(APIView):
    """Upload validated image, video, or document evidence for a news item."""

    permission_classes = [IsActiveVerifiedCitizen]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, news_id):
        news = NewsItem.objects.filter(id=news_id).first()
        if not news:
            return Response(
                {"success": False, "code": "NOT_FOUND", "message": "News item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        citizen = getattr(request.user, "citizen_profile", None)
        if not citizen:
            return Response(
                {"success": False, "code": "UNVERIFIED_CITIZEN", "message": "Verified citizen required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = SubmitEvidenceSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"success": False, "code": "VALIDATION_ERROR", "message": "Invalid evidence data."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        upload = request.FILES.get("file") or request.FILES.get("media")
        note = serializer.validated_data.get("note", "").strip()
        evidence_url = serializer.validated_data.get("evidence_url", "").strip()

        if not upload and not evidence_url and len(note) < 5:
            return Response(
                {
                    "success": False,
                    "code": "VALIDATION_ERROR",
                    "message": "Attach a valid file, evidence URL, or descriptive note.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        media_type = NewsEvidenceAttachment.MediaType.LINK
        original_filename = ""
        file_size = 0
        if upload:
            max_bytes = getattr(settings, "MAX_UPLOAD_SIZE_BYTES", 10 * 1024 * 1024)
            if upload.size > max_bytes:
                return Response(
                    {
                        "success": False,
                        "code": "FILE_TOO_LARGE",
                        "message": f"Evidence file exceeds {max_bytes // (1024 * 1024)} MB limit.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ext = os.path.splitext(upload.name or "")[1].lower()
            if ext not in ALLOWED_EVIDENCE_EXTENSIONS:
                return Response(
                    {
                        "success": False,
                        "code": "INVALID_FILE_TYPE",
                        "message": "Unsupported file type. Allowed: .jpg, .jpeg, .png, .webp, .mp4, .pdf.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            media_type = (
                NewsEvidenceAttachment.MediaType.VIDEO
                if ext == ".mp4"
                else NewsEvidenceAttachment.MediaType.DOCUMENT
                if ext == ".pdf"
                else NewsEvidenceAttachment.MediaType.IMAGE
            )
            original_filename = upload.name[:160]
            file_size = upload.size

        attachment = NewsEvidenceAttachment.objects.create(
            news=news,
            citizen=citizen,
            file=upload,
            media_type=media_type,
            original_filename=original_filename,
            file_size_bytes=file_size,
            note=note,
            evidence_url=evidence_url,
        )

        summary = LocationBasedVerificationService.build_verification_summary(news)
        return Response(
            {
                "success": True,
                "message": "Evidence uploaded.",
                "evidence_id": str(attachment.id),
                "verification_summary": summary,
            },
            status=status.HTTP_201_CREATED,
        )


class VerificationSummaryView(APIView):
    """Return aggregated verification stats, evidence, AI analysis, and official status."""

    permission_classes = [AllowAny]

    def get(self, request, news_id):
        news = NewsItem.objects.filter(id=news_id).first()
        if not news:
            return Response(
                {"success": False, "code": "NOT_FOUND", "message": "News item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        summary = LocationBasedVerificationService.build_verification_summary(news)
        return Response({"success": True, **summary}, status=status.HTTP_200_OK)
