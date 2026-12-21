from django.core.cache import cache
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from open_prices.api.stats.serializers import (
    TodayStatsQuerySerializer,
    TodayStatsSerializer,
    TotalStatsSerializer,
)
from open_prices.locations.models import Location
from open_prices.prices.models import Price
from open_prices.proofs.models import Proof
from open_prices.stats.models import TotalStats
from open_prices.users.models import User

TODAY_STATS_CACHE_TIMEOUT = 60  # 1 minute


class StatsView(APIView):
    @extend_schema(responses=TotalStatsSerializer, tags=["stats"])
    def get(self, request: Request) -> Response:
        total_stats = TotalStats.get_solo()
        serializer = TotalStatsSerializer(total_stats)
        return Response(serializer.data, status=200)


class TodayStatsView(APIView):
    @extend_schema(
        parameters=[TodayStatsQuerySerializer],
        responses=TodayStatsSerializer,
        tags=["stats"],
    )
    def get(self, request: Request) -> Response:
        """
        Live counts of the day: prices, proofs, new locations & new contributors
        (with prices), created since the start of the day.
        """
        query_serializer = TodayStatsQuerySerializer(data=request.query_params)
        query_serializer.is_valid(raise_exception=True)
        created__gte = query_serializer.validated_data.get(
            "created__gte"
        ) or timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)

        # 1 entry per start of day (max 100: quarter hours within 25 hours)
        cache_key = f"stats_today_{created__gte.isoformat()}"
        today_stats = cache.get(cache_key)
        if today_stats is None:
            today_stats = {
                "created__gte": created__gte,
                "price_count": Price.objects.filter(created__gte=created__gte).count(),
                "proof_count": Proof.objects.filter(  # draft proofs excluded
                    created__gte=created__gte
                ).count(),
                "location_with_price_count": Location.objects.has_prices()
                .filter(created__gte=created__gte)
                .count(),
                "user_with_price_count": User.objects.has_prices()
                .filter(created__gte=created__gte)
                .count(),
            }
            cache.set(cache_key, today_stats, timeout=TODAY_STATS_CACHE_TIMEOUT)

        serializer = TodayStatsSerializer(today_stats)
        return Response(serializer.data, status=200)
