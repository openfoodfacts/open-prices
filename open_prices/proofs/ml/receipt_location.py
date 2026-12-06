"""
Suggest locations for a receipt proof, using the store details extracted by
the LLM (see receipts.py): store_name & store_address.

v1: the candidates are the (OSM) locations of the user's previous receipts.
Benchmark: https://github.com/openfoodfacts/open-prices/wiki/Benchmark-receipt-metadata-prediction#location
"""

import datetime
import difflib
import re
import unicodedata
from collections import Counter

from django.conf import settings
from openfoodfacts.types import JSONType

from open_prices.locations import constants as location_constants
from open_prices.locations.models import Location
from open_prices.proofs import constants as proof_constants
from open_prices.proofs.models import Proof

LOCATION_SUGGESTION_LIMIT = 5
SOURCE_USER = "user"
# if the store name contains the location name (or the opposite), ex:
# "carrefour market gambetta" & "carrefour market"
NAME_CONTAINS_MIN_SCORE = 0.9
NAME_CONTAINS_MIN_LENGTH = 3
# bonus if the store address words are found in the location display name
ADDRESS_BONUS_MAX = 0.3


def normalize(value: str | None) -> str:
    """
    Lowercase, remove accents & punctuation, collapse spaces.
    Non-latin scripts are kept as is.
    """
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w]+", " ", value.lower()).split())


def get_user_location_counts(
    proof: Proof, before: datetime.datetime | None = None
) -> Counter:
    """
    Return the (OSM) locations of the proof owner's other receipts, with the
    number of receipts for each location.
    Only receipts: they show where the user shops (price tags can be taken in
    many shops by contributors, shop imports are done by the shop owners).

    :param before: only use the proofs created before this datetime (used to
        benchmark the suggestions on past proofs)
    """
    if not proof.owner or proof.owner == settings.ANONYMOUS_USER_ID:
        return Counter()
    proofs = Proof.objects.filter(
        owner=proof.owner,
        type=proof_constants.TYPE_RECEIPT,
        location__type=location_constants.TYPE_OSM,
    ).exclude(id=proof.id)
    if before:
        proofs = proofs.filter(created__lt=before)
    return Counter(proofs.values_list("location_id", flat=True))


def get_name_score(store_name: str, location: Location) -> float:
    """
    Similarity between the (normalized) store name and the location name or
    brand (the best of both), between 0 and 1.
    """
    best_score = 0.0
    for location_name in [location.osm_name, location.osm_brand]:
        location_name = normalize(location_name)
        if not store_name or not location_name:
            continue
        score = difflib.SequenceMatcher(None, store_name, location_name).ratio()
        if min(len(store_name), len(location_name)) >= NAME_CONTAINS_MIN_LENGTH and (
            location_name in store_name or store_name in location_name
        ):
            score = max(score, NAME_CONTAINS_MIN_SCORE)
        best_score = max(best_score, score)
    return best_score


def get_address_bonus(address_words: list[str], location: Location) -> float:
    """
    Share of the (normalized) store address words found in the location
    display name, between 0 and ADDRESS_BONUS_MAX.
    """
    if not address_words:
        return 0.0
    display_name_words = set(normalize(location.osm_display_name).split())
    found_count = sum(word in display_name_words for word in address_words)
    return ADDRESS_BONUS_MAX * found_count / len(address_words)


def get_location_suggestions(
    proof: Proof,
    data: JSONType,
    before: datetime.datetime | None = None,
    limit: int = LOCATION_SUGGESTION_LIMIT,
) -> list[dict]:
    """
    Rank the candidate locations of a receipt proof, using the store details
    extracted by the LLM.

    Score: name similarity (store_name vs osm_name & osm_brand) + address bonus
    (store_address vs osm_display_name). Ties: the location used the most by
    the user first.

    :param proof: the receipt proof
    :param data: the receipt extraction prediction data
    :param before: see get_user_location_counts
    :param limit: the max number of suggestions
    :return: the suggestions, best first: [{"location_id", "score", "sources"}]
    """
    user_location_counts = get_user_location_counts(proof, before=before)
    if not user_location_counts:
        return []

    store_name = normalize(data.get("store_name"))
    address_words = normalize(data.get("store_address")).split()
    scored_locations = [
        (
            get_name_score(store_name, location)
            + get_address_bonus(address_words, location),
            location,
        )
        for location in Location.objects.filter(id__in=user_location_counts.keys())
    ]
    scored_locations.sort(
        key=lambda x: (x[0], user_location_counts[x[1].id], -x[1].id), reverse=True
    )
    return [
        {
            "location_id": location.id,
            "score": round(score, 3),
            "sources": [SOURCE_USER],
        }
        for score, location in scored_locations[:limit]
    ]
