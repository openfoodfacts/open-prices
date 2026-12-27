from drf_spectacular.utils import extend_schema_field
from openfoodfacts import Flavor
from rest_framework import serializers

from open_prices.common.openfoodfacts import normalize_language_code
from open_prices.prices.models import Price
from open_prices.products.models import Product


class ProductFullSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = "__all__"


class ProductLastPriceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Price
        fields = [
            "id",
            "price",
            "price_per",
            "price_is_discounted",
            "price_without_discount",
            "discount_type",
            "currency",
            "date",
            "location_id",
            "location_osm_id",
            "location_osm_type",
            "created",
        ]


class ProductWithLastPriceSerializer(ProductFullSerializer):
    last_price = serializers.SerializerMethodField()

    @extend_schema_field(ProductLastPriceSerializer(allow_null=True))
    def get_last_price(self, obj: Product) -> dict | None:
        last_price_id = getattr(obj, "last_price_id", None)
        last_prices_by_id = self.context.get("last_prices_by_id")
        if last_prices_by_id is not None:
            price = last_prices_by_id.get(last_price_id) if last_price_id else None
        elif last_price_id is not None:
            price = Price.objects.filter(id=last_price_id).first()
        elif hasattr(obj, "last_price_id"):
            price = None
        else:
            price = (
                Price.objects.filter(product=obj, duplicate_of__isnull=True)
                .order_by("-date", "-created", "-id")
                .first()
            )
        if price is None:
            return None
        return ProductLastPriceSerializer(price).data


class ProductOffRequestSerializer(serializers.Serializer):
    """Payload of the OFF actions (off-update & off-upload-image)."""

    flavor = serializers.ChoiceField(
        choices=[flavor.value for flavor in Flavor], default=Flavor.off.value
    )
    product_language_code = serializers.CharField(default="en")

    def validate_product_language_code(self, value):
        language_code = normalize_language_code(value)
        if not language_code:
            raise serializers.ValidationError("Invalid language code")
        return language_code


class ProductOffUpdateRequestSerializer(ProductOffRequestSerializer):
    update_params = serializers.DictField(default=dict)


class ProductOffUploadImageRequestSerializer(ProductOffRequestSerializer):
    image_data_base64 = serializers.CharField()
