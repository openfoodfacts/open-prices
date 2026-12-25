from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, mixins, viewsets

from open_prices.api.challenges.filters import ChallengeFilter
from open_prices.api.challenges.serializers import (
    ChallengeFullSerializer,
    ChallengeSerializer,
)
from open_prices.challenges.models import Challenge


class ChallengeViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    queryset = Challenge.objects.with_status().prefetch_related("locations")
    serializer_class = ChallengeSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_class = ChallengeFilter
    ordering_fields = ["id", "is_published", "created"]
    ordering = ["id"]

    def get_queryset(self):
        queryset = self.queryset
        if self.action == "list":
            queryset = queryset.defer("categories_full", "labels_full")
        return queryset

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ChallengeFullSerializer
        return self.serializer_class
