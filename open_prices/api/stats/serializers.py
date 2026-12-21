import datetime

from django.utils import timezone
from rest_framework import serializers

from open_prices.stats.models import TotalStats

# the start of the caller's local day is always within the last 25 hours
# (a local day lasts up to 25 hours, on the day of the DST end)
TODAY_STATS_MAX_AGE = datetime.timedelta(hours=25)
# rounded down to the quarter hour: every timezone's midnight is on a quarter hour,
# and it limits the number of cache entries (see TodayStatsView)
TODAY_STATS_ROUNDING_MINUTES = 15


class TotalStatsSerializer(serializers.ModelSerializer):
    class Meta:
        model = TotalStats
        # fields = "__all__"
        exclude = ["id", "created"]


class TodayStatsQuerySerializer(serializers.Serializer):
    created__gte = serializers.DateTimeField(
        required=False,
        help_text="Start of the day (e.g. the caller's local midnight). Default: the start of the current UTC day. Must be within the last 25 hours. Rounded down to the quarter hour.",
    )

    def validate_created__gte(self, value):
        now = timezone.now()
        if value < now - TODAY_STATS_MAX_AGE or value > now:
            raise serializers.ValidationError("Must be within the last 25 hours.")
        value = value.astimezone(datetime.UTC)
        return value.replace(
            minute=value.minute - value.minute % TODAY_STATS_ROUNDING_MINUTES,
            second=0,
            microsecond=0,
        )


class TodayStatsSerializer(serializers.Serializer):
    created__gte = serializers.DateTimeField()
    price_count = serializers.IntegerField()
    proof_count = serializers.IntegerField()
    location_with_price_count = serializers.IntegerField()
    user_with_price_count = serializers.IntegerField()
