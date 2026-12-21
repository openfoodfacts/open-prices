import datetime

from django.utils import timezone
from rest_framework import serializers

from open_prices.stats.models import TotalStats

# the start of the caller's local day is always within the last 24 hours
TODAY_STATS_MAX_AGE = datetime.timedelta(hours=24)


class TotalStatsSerializer(serializers.ModelSerializer):
    class Meta:
        model = TotalStats
        # fields = "__all__"
        exclude = ["id", "created"]


class TodayStatsQuerySerializer(serializers.Serializer):
    created__gte = serializers.DateTimeField(
        required=False,
        help_text="Start of the day (e.g. the caller's local midnight). Default: the start of the current UTC day. Must be within the last 24 hours.",
    )

    def validate_created__gte(self, value):
        now = timezone.now()
        if value < now - TODAY_STATS_MAX_AGE or value > now:
            raise serializers.ValidationError("Must be within the last 24 hours.")
        return value


class TodayStatsSerializer(serializers.Serializer):
    created__gte = serializers.DateTimeField()
    price_count = serializers.IntegerField()
    proof_count = serializers.IntegerField()
    location_with_price_count = serializers.IntegerField()
    user_with_price_count = serializers.IntegerField()
