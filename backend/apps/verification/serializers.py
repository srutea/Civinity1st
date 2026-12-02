from rest_framework import serializers

from apps.verification.models import NewsVerificationResponse


class VerificationEligibilitySerializer(serializers.Serializer):
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()
    accuracy_meters = serializers.FloatField(min_value=0, required=False)
    accuracy = serializers.FloatField(min_value=0, required=False)
    timestamp = serializers.CharField(required=False, allow_blank=True, default="")

    def validate(self, attrs):
        acc = attrs.get("accuracy_meters")
        if acc is None:
            acc = attrs.get("accuracy")
        if acc is None:
            raise serializers.ValidationError("accuracy_meters is required.")
        attrs["accuracy_meters"] = acc
        return attrs


class SubmitLocationVerificationSerializer(serializers.Serializer):
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()
    accuracy_meters = serializers.FloatField(min_value=0, required=False)
    accuracy = serializers.FloatField(min_value=0, required=False)
    timestamp = serializers.CharField(required=False, allow_blank=True, default="")
    response_type = serializers.ChoiceField(
        choices=NewsVerificationResponse.ResponseType.choices
    )
    explanation = serializers.CharField(
        max_length=1000, required=False, allow_blank=True, default=""
    )
    evidence_url = serializers.URLField(
        required=False, allow_blank=True, default=""
    )
    evidence_note = serializers.CharField(
        max_length=500, required=False, allow_blank=True, default=""
    )

    def validate(self, attrs):
        acc = attrs.get("accuracy_meters")
        if acc is None:
            acc = attrs.get("accuracy")
        if acc is None:
            raise serializers.ValidationError("accuracy_meters is required.")
        attrs["accuracy_meters"] = acc
        return attrs


class SubmitEvidenceSerializer(serializers.Serializer):
    note = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    evidence_url = serializers.URLField(required=False, allow_blank=True, default="")
