"""
A list of rules, to clean up the data
"""

import logging
from datetime import timedelta

from django.db.models import Q
from django.db.models.functions import Length
from django.utils import timezone

from open_prices.common import openfoodfacts as common_openfoodfacts
from open_prices.moderation.models import Flag, FlagReason
from open_prices.prices import constants as price_constants
from open_prices.prices.outlier_detection import find_outliers
from open_prices.products.models import Product

logger = logging.getLogger(__name__)


def cleanup_products_with_long_barcodes() -> tuple[int, int]:
    """
    Remove products (and their prices) that have (too) long barcodes
    - long barcode = more than 13 characters
    - only if the product has an unknown source (aka not from OxF)
    - only if the price came from the validation workflows
    Returns the number of products & prices deleted
    """
    # init
    product_deleted_count = 0
    price_deleted_count = 0

    # products with long barcodes
    product_queryset = Product.objects.annotate(
        code_length_annotated=Length("code")
    ).filter(source=None, code_length_annotated__gt=13)
    print(f"Found {product_queryset.count()} products with long barcodes")

    # build the price source filter query
    source_query = Q()
    for source in price_constants.PRICE_CREATED_FROM_PRICE_TAG_VALIDATION_SOURCE_LIST:
        source_query |= Q(source__contains=source)

    # loop on each product
    for product in product_queryset:
        product_prices_from_source_queryset = product.prices.filter(source_query)
        if product_prices_from_source_queryset.exists():
            for price in product_prices_from_source_queryset.all():
                price.delete()  # delete 1 by 1 to trigger signals
                price_deleted_count += 1
            if product.prices.count() == 0:
                product.delete()
                product_deleted_count += 1

    return product_deleted_count, price_deleted_count


def cleanup_products_with_invalid_barcodes() -> tuple[int, int]:
    """
    Remove products (and their prices) that have invalid barcodes
    invalid barcode = invalid check digit
    - only if the product has an unknown source (aka not from OxF)
    - only if the price came from the validation workflows
    Returns the number of products & prices deleted
    """
    # init
    product_deleted_count = 0
    price_deleted_count = 0

    # products with invalid barcodes
    product_code_list = Product.objects.filter(source=None).values_list(
        "code", flat=True
    )
    product_code_invalid_list = [
        code
        for code in product_code_list
        if not common_openfoodfacts.barcode_is_valid(code)
    ]
    product_queryset = Product.objects.filter(code__in=product_code_invalid_list)
    print(f"Found {product_queryset.count()} products with invalid barcodes")

    # build the price source filter query
    source_query = Q()
    for source in price_constants.PRICE_CREATED_FROM_PRICE_TAG_VALIDATION_SOURCE_LIST:
        source_query |= Q(source__contains=source)

    # loop on each product
    for product in product_queryset:
        product_prices_from_source_queryset = product.prices.filter(source_query)
        if product_prices_from_source_queryset.exists():
            for price in product_prices_from_source_queryset.all():
                price.delete()  # delete 1 by 1 to trigger signals
                price_deleted_count += 1
            if product.prices.count() == 0:
                product.delete()
                product_deleted_count += 1

    return product_deleted_count, price_deleted_count


def create_flags_from_price_outliers(only_yesterday: bool = True) -> int:
    """Create flags for each price outlier detected.

    :param only_yesterday: if True, only look for outliers for prices that were
        created yesterday.
    :return: the number of flags created
    """
    target_date = (
        (timezone.now() - timedelta(days=1)).date() if only_yesterday else None
    )
    outliers = list(find_outliers(target_date=target_date))

    created_count = 0
    for price in outliers:
        is_higher = price.price >= price.median
        if (
            Flag.objects.filter_by_content_object(price)
            .filter(reason=FlagReason.WRONG_PRICE_VALUE)
            .exists()
        ):
            continue
        flag = Flag.objects.create(
            content_object=price,
            reason=FlagReason.WRONG_PRICE_VALUE,
            source="outlier-detection",
            comment=(
                f"Price is {'higher' if is_higher else 'lower'} than "
                f"{'3 * median' if is_higher else 'median / 3'} "
                f"(price: {price.price}, median: {price.median})"
            ),
        )
        logger.info("New flag created for price outlier %s: %s", price.id, flag)
        created_count += 1
    return created_count
