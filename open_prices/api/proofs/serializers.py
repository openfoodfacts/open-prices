from collections.abc import Mapping
from typing import Any

from rest_framework import serializers

from open_prices.api.locations.serializers import LocationSerializer
from open_prices.common import history
from open_prices.locations.models import Location
from open_prices.prices.models import Price
from open_prices.proofs import constants as proof_constants
from open_prices.proofs.models import (
    PriceTag,
    PriceTagPrediction,
    Proof,
    ProofPrediction,
    ReceiptItem,
)
from open_prices.proofs.validators import PROOF_TYPE_FIELD_RULES

PROOF_TYPE_FIELD_EXTRA_KWARGS: dict[str, dict[str, str]] = {
    "owner_consumption": {
        "help_text": (
            "Only applies to RECEIPT and GDPR_REQUEST proofs. Passing false on other "
            "proof types has no effect and is ignored; passing true returns a "
            "validation error."
        ),
    },
    "ready_for_price_tag_validation": {
        "help_text": (
            "Only applies to PRICE_TAG proofs when ready_for_llm_processing is true. "
            "Passing false on other proof types has no effect and is ignored; passing "
            "true returns a validation error."
        ),
    },
    "receipt_price_count": {
        "help_text": (
            "Receipt's number of prices (user input). Only applies to RECEIPT proofs."
        ),
    },
    "receipt_price_total": {
        "help_text": (
            "Receipt's total amount (user input). Only applies to RECEIPT proofs."
        ),
    },
    "receipt_online_delivery_costs": {
        "help_text": (
            "Receipt's online delivery costs (user input). Only applies to RECEIPT "
            "proofs."
        ),
    },
}


class BaseProofWriteSerializer(serializers.ModelSerializer):
    """Add proof-type compatibility hints when malformed values fail field parsing."""

    def _get_effective_proof_type(self, data: Any) -> str | None:
        raw_type = data.get("type") if isinstance(data, Mapping) else None
        if raw_type not in (None, ""):
            return str(raw_type)
        if isinstance(self.instance, Proof):
            return self.instance.type
        return None

    def to_internal_value(self, data: Any) -> Any:
        try:
            return super().to_internal_value(data)
        except serializers.ValidationError as exc:
            if not isinstance(exc.detail, dict):
                raise
            effective_type = self._get_effective_proof_type(data)
            if effective_type not in proof_constants.TYPE_LIST:
                raise
            detail = dict(exc.detail)
            updated = False
            for field_name, rule in PROOF_TYPE_FIELD_RULES.items():
                allowed_types, compatibility_msg = rule
                if field_name in detail and effective_type not in allowed_types:
                    field_errors = list(detail[field_name])
                    field_errors.append(
                        serializers.ErrorDetail(compatibility_msg, code="invalid")
                    )
                    detail[field_name] = field_errors
                    updated = True
            if updated:
                raise serializers.ValidationError(detail) from exc
            raise


class ProofPredictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProofPrediction
        fields = [
            "type",
            "model_name",
            "model_version",
            "data",
            "value",
            "max_confidence",
            "created",
        ]


class ProofSerializer(serializers.ModelSerializer):
    location_id = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.all(), source="location"
    )

    class Meta:
        model = Proof
        # fields = "__all__"
        exclude = ["location"]


class ProofHalfFullSerializer(ProofSerializer):
    location = LocationSerializer()

    class Meta:
        model = Proof
        fields = "__all__"


class ProofFullSerializer(ProofSerializer):
    location = LocationSerializer()
    predictions = ProofPredictionSerializer(many=True, read_only=True)

    class Meta:
        model = Proof
        fields = "__all__"


class ProofUploadSerializer(serializers.ModelSerializer):
    file = serializers.FileField(required=True, use_url=False)
    location_id = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.all(), source="location", required=False
    )

    class Meta:
        model = Proof
        fields = ["file"] + Proof.CREATE_FIELDS
        extra_kwargs = PROOF_TYPE_FIELD_EXTRA_KWARGS


class ProofDraftUploadSerializer(serializers.ModelSerializer):
    """Serializer for draft proof upload - accepts only the file and type fields."""

    file = serializers.FileField(required=True, use_url=False)

    class Meta:
        model = Proof
        fields = ["file", "type"]


class DraftProofAnonymizeRequestSerializer(serializers.Serializer):
    """Serializer for payload when anonymizing a receipt."""

    bounding_boxes = serializers.ListField(
        child=serializers.ListField(
            child=serializers.FloatField(),
            min_length=4,
            max_length=4,
        ),
        min_length=1,
    )

    def validate_bounding_boxes(self, value):
        for bounding_box in value:
            x_min, y_min, x_max, y_max = bounding_box
            if x_min >= x_max or y_min >= y_max:
                raise serializers.ValidationError(
                    "Bounding box coordinates are invalid"
                )
            if x_min < 0 or y_min < 0 or x_max > 1 or y_max > 1:
                raise serializers.ValidationError(
                    "Bounding box coordinates are out of bounds"
                )
        return value


class ProofCreateSerializer(BaseProofWriteSerializer):
    location_id = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.all(), source="location", required=False
    )

    class Meta:
        model = Proof
        fields = Proof.FILE_FIELDS + Proof.CREATE_FIELDS
        extra_kwargs = PROOF_TYPE_FIELD_EXTRA_KWARGS


class ProofUpdateSerializer(BaseProofWriteSerializer):
    location_id = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.all(), source="location", required=False
    )

    class Meta:
        model = Proof
        fields = Proof.UPDATE_FIELDS + ["location_id"]
        extra_kwargs = PROOF_TYPE_FIELD_EXTRA_KWARGS

    def update(self, instance, validated_data):
        location = validated_data.get("location")
        if location:
            # Proof.set_location() resolves the location from the osm fields,
            # so align them with the new location (None for online locations)
            validated_data["location_osm_id"] = location.osm_id
            validated_data["location_osm_type"] = location.osm_type
        return super().update(instance, validated_data)


class ProofProcessWithGeminiSerializer(serializers.Serializer):
    files = serializers.ListField(
        child=serializers.FileField(required=True, use_url=False)
    )
    mode = serializers.CharField()  # TODO: this mode param should be used to select the prompt to execute, unimplemented for now


class ProofHistorySerializer(history.HistorySerializer):
    pass


class PriceTagPredictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceTagPrediction
        fields = [
            "type",
            "model_name",
            "model_version",
            "schema_version",
            "data",
            "created",
        ]


class PriceTagFullSerializer(serializers.ModelSerializer):
    price_id = serializers.PrimaryKeyRelatedField(read_only=True)
    predictions = PriceTagPredictionSerializer(many=True, read_only=True)
    proof = ProofHalfFullSerializer()
    image_path = serializers.CharField(read_only=True)  # from model property

    class Meta:
        model = PriceTag
        exclude = ["price"]


class PriceTagCreateSerializer(serializers.ModelSerializer):
    proof_id = serializers.PrimaryKeyRelatedField(
        queryset=Proof.objects.all(), source="proof"
    )
    price_id = serializers.PrimaryKeyRelatedField(
        queryset=Price.objects.all(), source="price", required=False
    )

    class Meta:
        model = PriceTag
        fields = PriceTag.CREATE_FIELDS


class PriceTagUpdateSerializer(serializers.ModelSerializer):
    price_id = serializers.PrimaryKeyRelatedField(
        queryset=Price.objects.all(), source="price"
    )

    class Meta:
        model = PriceTag
        fields = PriceTag.UPDATE_FIELDS


class ReceiptItemFullSerializer(serializers.ModelSerializer):
    proof_id = serializers.PrimaryKeyRelatedField(
        queryset=Proof.objects.all(), source="proof"
    )
    price_id = serializers.PrimaryKeyRelatedField(
        queryset=Price.objects.all(), source="price"
    )

    class Meta:
        model = ReceiptItem
        exclude = ["price", "proof"]
