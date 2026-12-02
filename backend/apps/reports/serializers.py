from rest_framework import serializers

from apps.reports.models import NewsItem
from apps.verification.services.location_verification_service import (
    LocationBasedVerificationService,
)


class NewsItemListSerializer(serializers.ModelSerializer):
    area_name = serializers.SerializerMethodField()
    distance_meters = serializers.SerializerMethodField()
    verification_summary = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    description = serializers.CharField(source="summary", read_only=True)

    class Meta:
        model = NewsItem
        fields = (
            "id",
            "title",
            "summary",
            "description",
            "category",
            "image_url",
            "event_latitude",
            "event_longitude",
            "event_location_label",
            "area_id",
            "area_name",
            "verification_radius_meters",
            "distance_meters",
            "official_verification_status",
            "ai_verdict",
            "ai_confidence",
            "ai_summary",
            "source_name",
            "is_breaking",
            "created_at",
            "verification_summary",
        )

    def get_area_name(self, obj: NewsItem) -> str:
        if obj.area:
            if obj.area.parent:
                return f"{obj.area.name_en}, {obj.area.parent.name_en}"
            return obj.area.name_en
        return obj.event_location_label

    def get_distance_meters(self, obj: NewsItem) -> float | None:
        distances = self.context.get("distance_map", {})
        val = distances.get(obj.id)
        return round(val, 1) if val is not None else None

    def get_image_url(self, obj: NewsItem) -> str | None:
        if not obj.media_file:
            return None
        request = self.context.get("request")
        url = obj.media_file.url
        return request.build_absolute_uri(url) if request else url

    def get_verification_summary(self, obj: NewsItem) -> dict:
        summary = LocationBasedVerificationService.build_verification_summary(obj)
        return {
            "total_eligible_participants": summary["total_eligible_participants"],
            "total_responses": summary["total_responses"],
            "supporting_responses": summary["supporting_responses"],
            "contradicting_responses": summary["contradicting_responses"],
            "evidence_count": summary["evidence_count"],
        }


class NewsItemDetailSerializer(NewsItemListSerializer):
    my_verification = serializers.SerializerMethodField()

    class Meta(NewsItemListSerializer.Meta):
        fields = NewsItemListSerializer.Meta.fields + (
            "body",
            "source_url",
            "updated_at",
            "my_verification",
        )

    def get_verification_summary(self, obj: NewsItem) -> dict:
        return LocationBasedVerificationService.build_verification_summary(obj)

    def get_my_verification(self, obj: NewsItem) -> dict | None:
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return None
        profile = getattr(request.user, "citizen_profile", None)
        if not profile:
            return None
        resp = obj.verification_responses.filter(citizen=profile).first()
        if not resp:
            return None
        return {
            "id": str(resp.id),
            "response_type": resp.response_type,
            "explanation": resp.explanation,
            "evidence_url": resp.evidence_url,
            "evidence_note": resp.evidence_note,
            "distance_bucket": resp.distance_bucket,
            "verified_at": resp.verified_at.isoformat(),
        }


class SubmitNewsSerializer(serializers.Serializer):
    title = serializers.CharField(min_length=8, max_length=180)
    description = serializers.CharField(min_length=15, max_length=3000)
    category = serializers.ChoiceField(choices=NewsItem.Category.choices)
    event_location_label = serializers.CharField(min_length=3, max_length=140)
    event_latitude = serializers.FloatField()
    event_longitude = serializers.FloatField()
    source_url = serializers.URLField(required=False, allow_blank=True, default="")
