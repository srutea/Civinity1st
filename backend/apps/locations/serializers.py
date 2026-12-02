from rest_framework import serializers

from apps.locations.models import BangladeshArea


class BangladeshAreaSerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source="parent.name_en", read_only=True, default="")
    display_label = serializers.SerializerMethodField()

    class Meta:
        model = BangladeshArea
        fields = (
            "id",
            "name_en",
            "name_bn",
            "level",
            "pcode",
            "parent_id",
            "parent_name",
            "display_label",
            "center_lat",
            "center_lng",
            "default_radius_km",
        )

    def get_display_label(self, obj: BangladeshArea) -> str:
        if obj.parent:
            return f"{obj.name_en}, {obj.parent.name_en}"
        return obj.name_en
