import datetime
import functools
import itertools
import json
import re
import time
import zlib
from collections.abc import Iterator
from logging import getLogger

import openfoodfacts
import requests
import tqdm
from django.conf import settings
from django.utils import timezone
from openfoodfacts import (
    API,
    APIVersion,
    Country,
    DatasetType,
    Environment,
    Flavor,
    ProductDataset,
)
from openfoodfacts.dataset import DATASET_FILE_NAMES
from openfoodfacts.images import generate_image_url
from openfoodfacts.taxonomy import (
    create_taxonomy_mapping,
    get_taxonomy,
    map_to_canonical_id,
)
from openfoodfacts.types import COUNTRY_CODE_TO_NAME, JSONType
from openfoodfacts.utils import URLBuilder, http_session

logger = getLogger(__name__)

OFF_CREATE_FIELDS = [
    "product_name",
    "product_quantity",
    "product_quantity_unit",
    "quantity",
    "categories_tags",
    "brands",
    "brands_tags",
    "labels_tags",
    "image_url",
    "nutriscore_grade",
    "ecoscore_grade",
    "nova_group",
    "creator",
    "unique_scans_n",
]
OFF_UPDATE_FIELDS = OFF_CREATE_FIELDS + ["source", "source_last_synced"]
# Product fields that users can write to Product Opener via the Open Prices account
# (off-update endpoint): the fields of the web app "add product" form
OFF_PRODUCT_WRITE_FIELDS = [
    "product_name",
    "brands",
    "quantity",
    "categories",
    "stores",
    "countries",
    "lang",
]
# OFF fields renamed in the recent product schemas (API v3.1+ & JSONL exports)
# {off_field: product_field}
OFF_RENAMED_FIELDS = {
    "environmental_score_grade": "ecoscore_grade",
}
# fields requested to the OFF API (with their recent names)
OFF_API_FIELDS = [
    field for field in OFF_CREATE_FIELDS if field not in OFF_RENAMED_FIELDS.values()
] + list(OFF_RENAMED_FIELDS.keys())

# the product_type of the products of each flavor (in the dumps & Redis events)
FLAVOR_PRODUCT_TYPE = {
    Flavor.off: "food",
    Flavor.obf: "beauty",
    Flavor.opff: "petfood",
    Flavor.opf: "product",
}


# Taxonomy mapping generation takes ~200ms, so we cache it to avoid
# recomputing it for each request.
_cached_create_taxonomy_mapping = functools.lru_cache()(create_taxonomy_mapping)
# Also cache the get_taxonomy function to avoid reading from disk at each
# request.
_cached_get_taxonomy = functools.lru_cache()(get_taxonomy)


def normalize_taxonomized_tags(taxonomy_type: str, value_tags: list[str]) -> list[str]:
    """Normalizes a list of tags based on the taxonomy type.

    :param taxonomy_type: The type of taxonomy ('category', 'label', or 'origin').
    :param value_tags: A list of tag values to normalize (e.g. ["fr: Boissons"]).
    :raises RuntimeError: If the taxonomy type is not one of 'category', 'label', or 'origin'
    :raises ValueError: If the value_tag could not be mapped to a canonical ID.
    :return: The normalized tags (e.g., ["en:beverages"]). The order of the tags is the same as the input list.
    """
    if taxonomy_type not in ("category", "label", "origin"):
        raise RuntimeError(
            f"Invalid taxonomy type: {taxonomy_type}. Expected one of 'category', 'label', or 'origin'."
        )

    # Use the cached version of the get_taxonomy function to avoid
    # creating it multiple times.
    category_taxonomy = _cached_get_taxonomy(taxonomy_type)
    # the tag (category or label tag) can be provided by the mobile app in any
    # language, with language prefix (ex: `fr: Boissons`).
    # We need to map it to the canonical id (ex: `en:beverages`) to store it
    # in the database.
    # The `map_to_canonical_id` function maps the value (ex:
    # `fr: Boissons`) to the canonical id (ex: `en:beverages`).
    # We use the cached version of this function to avoid
    # creating it multiple times.
    # If the entry does not exist in the taxonomy, the tag will
    # be set to the tag version of the value (ex: `fr:boissons`).
    taxonomy_mapping = _cached_create_taxonomy_mapping(category_taxonomy)
    mapped_tags = map_to_canonical_id(taxonomy_mapping, value_tags)
    # Keep the order of the tags as they were provided
    return [mapped_tags[k] for k in mapped_tags]


def get_taxonomy_children_tags_from_parent_list(
    taxonomy_type: str, parent_list: list[str], include_parent_list: bool = False
) -> list[str]:
    """Gets a list of all children for a given taxonomy type and parent list.

    :param taxonomy_type: The type of taxonomy ('category', 'label', 'origin'...).
    :param parent_list: A list of parent tags (e.g., ["en:beverages"]).
    :param include_parent_list: Whether to include the parent tags in the result.
    :return: A list of all children tags (e.g., ["en:beverages", "en:sodas", "en:juices"]).

    TODO: manage parent_list categories coming from different taxonomies (food & non-food)
    """
    taxonomy = _cached_get_taxonomy(taxonomy_type)
    children_tags = [] if not include_parent_list else parent_list.copy()

    for parent in parent_list:
        parent_node = taxonomy[parent]

        # the parent node might not be in this taxonomy (e.g. non-food)
        # the parent node might not have children
        if not (parent_node and parent_node.children):
            continue

        parent_children_node_list = parent_node.get_children_hierarchy()
        parent_children_node_id_list = [node.id for node in parent_children_node_list]
        children_tags.extend(parent_children_node_id_list)

    # remove duplicates
    children_tags = list(set(children_tags))

    return children_tags


def authenticate(username, password):
    """
    Request: POST with form data
    Response:
    - 200: {"status":1,"status_verbose":"user signed-in","user":{"admin":0,"cc":"fr","country":"en:france","moderator":1,"name":"Prenom","preferred_language":"fr"},"user_id":"username"}  # noqa
    - 403: {"status": 0,"status_verbose": "user not signed-in"}
    """
    data = {"user_id": username, "password": password, "body": 1}
    headers = {"User-Agent": settings.OFF_USER_AGENT}
    return requests.post(f"{settings.OAUTH2_SERVER_URL}", data=data, headers=headers)


def remove_nul_characters(value):
    """Remove the NUL characters (\\x00) from a string, or from the strings of a list."""
    if isinstance(value, str):
        return value.replace("\x00", "")
    if isinstance(value, list):
        return [remove_nul_characters(item) for item in value]
    return value


# HTML entities added by Product Opener to the text fields when a product is saved
# (remove_tags_and_quote, see openfoodfacts/openfoodfacts-server#1769)
# "&" is not encoded by Product Opener: "&amp;" is left as is
PRODUCT_OPENER_HTML_ENTITIES = {"&quot;": '"', "&lt;": "<", "&gt;": ">"}


def unescape_html_entities(value):
    """Decode the HTML entities added by Product Opener, in a string or in the strings of a list.

    Product Opener encodes them when a product is saved, see remove_tags_and_quote:
    https://github.com/openfoodfacts/openfoodfacts-server/blob/246c2a621a11ec5a94ee9e58933e2f8d29e42d44/lib/ProductOpener/Text.pm#L611-L626
    """
    if isinstance(value, str):
        for entity, character in PRODUCT_OPENER_HTML_ENTITIES.items():
            value = value.replace(entity, character)
        return value
    if isinstance(value, list):
        return [unescape_html_entities(item) for item in value]
    return value


def build_product_dict(product: JSONType, flavor) -> JSONType:
    from open_prices.products.models import Product

    # Step 1: init
    product_dict = dict()
    product_dict["source"] = flavor
    product_dict["source_last_synced"] = timezone.now()

    # Step 2: build the product dict
    # fields missing from the product are reset to their default value,
    # to avoid keeping stale values (e.g. food scores after a move to OBF)
    for off_field in OFF_CREATE_FIELDS:
        if off_field in product:
            product_dict[off_field] = product[off_field]
        else:
            product_dict[off_field] = Product._meta.get_field(off_field).get_default()
    # renamed fields: the recent name wins over the old one (if both are present)
    for off_field, product_field in OFF_RENAMED_FIELDS.items():
        if off_field in product:
            product_dict[product_field] = product[off_field]

    # Step 3: cleanup
    # fix product_quantity
    product_quantity = int(product_dict.get("product_quantity") or 0)
    if product_quantity >= 100_000:
        # If the product quantity is too high, it's probably an
        # error, and may cause an OutOfRangeError in the database
        product_dict["product_quantity"] = None
    # fix unique_scans_n (avoid null value)
    if not product_dict.get("unique_scans_n"):
        product_dict["unique_scans_n"] = 0
    # remove NUL characters (some OxF products have them, PostgreSQL rejects them)
    # & decode the HTML entities stored by Product Opener (e.g. &quot;)
    for key, value in product_dict.items():
        product_dict[key] = unescape_html_entities(remove_nul_characters(value))

    return product_dict


def generate_main_image_url(
    code: str, images: JSONType, lang: str, flavor: Flavor = Flavor.off
) -> str | None:
    """Generate the URL of the main image of a product.

    :param code: The code of the product
    :param images: The images of the product
    :param lang: The main language of the product
    :return: The URL of the main image of the product or None if no image is
      available.
    """
    # new images schema (Product Opener schema 1002+, products saved since 2025-06):
    # the selected images are in images["selected"][image_type][lang]
    # (the dumps mix both schemas: products are stored with the schema of their last save)
    if "selected" in images or "uploaded" in images:
        images = {
            f"front_{front_lang}": front_image
            for front_lang, front_image in (
                images.get("selected", {}).get("front") or {}
            ).items()
        }

    image_key = None
    if f"front_{lang}" in images:
        image_key = f"front_{lang}"
    else:
        for key in (k for k in images if k.startswith("front_")):
            image_key = key
            break

    if image_key:
        image_rev = images[image_key]["rev"]
        image_id = f"{image_key}.{image_rev}.400"
        return generate_image_url(
            code,
            image_id=image_id,
            flavor=flavor,
            environment=Environment[settings.ENVIRONMENT],
        )

    return None


def get_product(code: str, flavor: Flavor = Flavor.off) -> JSONType | None:
    client = API(
        user_agent=settings.OFF_USER_AGENT,
        username=None,
        password=None,
        country=Country.world,
        flavor=flavor,
        # same product schema as the JSONL exports (see import_product_db)
        # e.g. brands_tags with the "xx:" prefix
        version=APIVersion.v3_5,
        environment=Environment[settings.ENVIRONMENT],
    )
    # only request the fields we store (the full product is ~30x bigger)
    return client.product.get(code, fields=OFF_API_FIELDS)


def get_product_dict(code: str, flavor: Flavor = Flavor.off) -> JSONType | None:
    """Get product information from Open Food Facts API.

    If the product is not found, returns an empty dictionary.
    If an error occurs, returns None.

    :param code: the product code to look up
    :param flavor: the flavor of the API to use (default: Flavor.off)
    :return: a dictionary containing the product information, or None if an error
        occurs
    """
    try:
        response = get_product(code=code, flavor=flavor)
    except Exception:
        logger.exception("Error returned from Open Food Facts")
        return None

    if response:
        return build_product_dict(response, flavor)
    return {}


def iter_dump_products(dataset, flavor: Flavor):
    """Yield the (code, product_dict, last_modified) of the dump products to import.

    Skips the products without a (valid) code, the duplicates, the products of
    another product_type, and the products without a last_modified date (or
    modified today).
    """
    seen_codes = set()
    # the dataset was created after the start of the day, every product updated
    # after should be skipped, as we don't know the exact creation time of the
    # dump
    start_datetime = datetime.datetime.now(tz=datetime.UTC).replace(
        hour=0, minute=0, second=0
    )

    for product in tqdm.tqdm(dataset):
        # Skip products without a code, or with wrong code
        if ("code" not in product) or (not product["code"].isdigit()):
            continue
        product_code = product["code"]

        # Skip duplicate products
        if product_code in seen_codes:
            continue
        seen_codes.add(product_code)

        # Skip products of another product_type: stale copies of products
        # moved to another flavor (some products have no product_type)
        product_type = product.get("product_type")
        if product_type and product_type != FLAVOR_PRODUCT_TYPE.get(flavor):
            continue

        # Convert last_modified_t to a datetime object
        # (sometimes the field is a string, convert to int first)
        product_last_modified_t = product.get("last_modified_t")
        if isinstance(product_last_modified_t, str):
            product_last_modified_t = int(product_last_modified_t)
        # Skip products that have no last_modified date
        if not product_last_modified_t:
            continue
        product_source_last_modified = datetime.datetime.fromtimestamp(
            product_last_modified_t, tz=datetime.UTC
        )

        # Skip products that have been modified today (more recent updates are
        # possible)
        if product_source_last_modified >= start_datetime:
            print(f"Skipping {product_code}")
            continue

        # Build product dict to create/update
        product_dict = build_product_dict(product, flavor)
        product_dict["code"] = product_code
        # Some products have no "lang" field (especially non-OFF products)
        product_lang = product.get("lang", product.get("lc", "en"))
        product_dict["image_url"] = generate_main_image_url(
            product_code, product.get("images", {}), product_lang, flavor=flavor
        )

        yield product_code, product_dict, product_source_last_modified


def import_product_batch(
    batch: list, flavor: Flavor, force_update: bool = False
) -> tuple[int, int]:
    """Create the new products & update the existing ones of a batch.

    :param batch: list of (code, product_dict, last_modified), see iter_dump_products
    :return: the number of products added & updated
    """
    from open_prices.products.models import Product

    codes = [code for code, _, _ in batch]
    existing_product_codes = set(
        Product.objects.filter(code__in=codes).values_list("code", flat=True)
    )
    # existing products that can be updated (see ProductQuerySet.to_update_in_sync_task)
    products_to_sync = {
        product.code: product
        for product in Product.objects.to_update_in_sync_task(
            codes=codes, flavor=flavor
        ).only("code", "source_last_synced", *OFF_CREATE_FIELDS)
    }

    products_to_upsert = list()
    added_count = 0
    updated_count = 0
    for code, product_dict, product_source_last_modified in batch:
        # Case 1: new product (not in OP database)
        if code not in existing_product_codes:
            products_to_upsert.append(Product(**product_dict))
            added_count += 1
            continue

        # Case 2: existing product (already in OP database)
        # (the product can be missing, e.g. if it exists with another flavor)
        existing_product = products_to_sync.get(code)
        if not existing_product:
            continue
        if force_update:
            # at least 1 OFF_CREATE_FIELDS field should be different to update the product
            if all(
                getattr(existing_product, field) == product_dict.get(field)
                for field in OFF_CREATE_FIELDS
            ):
                continue
        # the product should have been modified since the last sync (or never synced)
        elif (
            existing_product.source_last_synced
            and existing_product.source_last_synced >= product_source_last_modified
        ):
            continue
        products_to_upsert.append(Product(**product_dict))
        updated_count += 1

    # new & existing products: a single upsert (much faster than bulk_update)
    Product.objects.bulk_create(
        products_to_upsert,
        update_conflicts=True,
        update_fields=OFF_UPDATE_FIELDS,
        unique_fields=["code"],
    )
    return added_count, updated_count


def get_dump_url(flavor: Flavor, obsolete: bool = False) -> str:
    """The URL of the JSONL dump of a flavor (same as openfoodfacts.get_dataset)"""
    file_name = DATASET_FILE_NAMES[flavor][DatasetType.jsonl]
    if obsolete:
        file_name = file_name.replace(".jsonl.gz", "_obsolete.jsonl.gz")
    return f"{URLBuilder.static(flavor, Environment.org)}/data/{file_name}"


def stream_jsonl(
    url: str, max_retries: int = 10, retry_delay: int = 10
) -> Iterator[JSONType]:
    """Stream a (gzipped) JSONL file over HTTP, and yield its lines as dicts.

    Nothing is saved to disk. If the connection drops, the download resumes at
    the same byte (HTTP Range) with the same decompressor.

    :param max_retries: the number of consecutive failed connections (without
      any data received) before giving up
    :param retry_delay: the delay (in seconds) before reconnecting
    """
    decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
    offset = 0
    buffer = b""
    retries = 0
    while True:
        try:
            with http_session.get(
                url, headers={"Range": f"bytes={offset}-"}, stream=True, timeout=120
            ) as response:
                if response.status_code != 206:
                    raise RuntimeError(
                        f"Unexpected status {response.status_code} for {url}"
                    )
                for chunk in response.iter_content(1 << 20):
                    data = decompressor.decompress(chunk)
                    # multi-member gzip: start a new decompressor on the next member
                    while decompressor.eof and decompressor.unused_data:
                        rest = decompressor.unused_data
                        decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
                        data += decompressor.decompress(rest)
                    offset += len(chunk)
                    retries = 0
                    buffer += data
                    *lines, buffer = buffer.split(b"\n")
                    for line in lines:
                        if line.strip():
                            yield json.loads(line)
            break
        except requests.RequestException as e:
            retries += 1
            if retries > max_retries:
                raise
            print(f"Connection lost at byte {offset} ({e}), retrying in {retry_delay}s")
            time.sleep(retry_delay)
    if buffer.strip():
        yield json.loads(buffer)


class StreamingProductDataset:
    """Same interface as openfoodfacts.ProductDataset (iterate over the products),
    but streams the JSONL dump instead of downloading it: no disk space needed
    (the OFF dump doesn't fit on the server disk)."""

    def __init__(self, flavor: Flavor = Flavor.off, obsolete: bool = False):
        self.url = get_dump_url(flavor, obsolete=obsolete)

    def __iter__(self) -> Iterator[JSONType]:
        return stream_jsonl(self.url)


def import_product_db(
    flavor: Flavor = Flavor.off,
    obsolete: bool = False,
    force_update: bool = False,
    batch_size: int = 1000,
    stream: bool = False,
) -> dict[str, int]:
    """Import from DB JSONL dump to create/update product table.

    :param flavor: the flavor of the dataset to import (OFF, OBF, OPFF, OPF)
    :param obsolete: whether to import the obsolete dataset (only for OFF flavor)
    :param force_update: whether to force update products even if they have not been modified since (but have at least one of OFF_CREATE_FIELDS to be updated)  # noqa
    :param batch_size: the number of products to create/update in a single
      transaction, defaults to 1000
    :param stream: whether to stream the dump instead of downloading it first
      (no disk space needed), defaults to False
    :return: the number of products added & updated
    """
    print(
        f"Launching import_product_db (flavor={flavor}, obsolete={obsolete}, stream={stream})"  # noqa
    )
    if stream:
        dataset = StreamingProductDataset(flavor=flavor, obsolete=obsolete)
    else:
        dataset = ProductDataset(
            flavor=flavor,
            dataset_type=DatasetType.jsonl,
            force_download=True,
            download_newer=True,
            obsolete=obsolete,
        )

    added_count = 0
    updated_count = 0
    products = iter_dump_products(dataset, flavor)
    while batch := list(itertools.islice(products, batch_size)):
        batch_added_count, batch_updated_count = import_product_batch(
            batch, flavor, force_update=force_update
        )
        added_count += batch_added_count
        updated_count += batch_updated_count
        print(f"Products: {added_count} added, {updated_count} updated")

    print(f"Products: {added_count} added, {updated_count} updated. Done!")
    return {"added": added_count, "updated": updated_count}


def barcode_is_valid(barcode: str) -> bool:
    return (
        barcode.isnumeric()
        and len(barcode) >= 6
        and openfoodfacts.barcode.has_valid_check_digit(barcode)
    )


def barcode_fix_short_codes_from_usa(barcode: str) -> str:
    """
    Fix short barcodes from USA

    10, 11 or 12 digits: pad them to 12 digits and calculate their check digit

    This function is based on the fact that most of the short barcodes are from
    the USA, and that they can be converted to a valid EAN-13 barcode by
    padding them with zeros to the left, and adding a leading zero.

    :param barcode: the barcode to fix
    :return: the 13-digit fixed and valid barcode, or the original barcode if
    it cannot be fixed
    """
    if not barcode.isnumeric():
        return barcode

    if len(barcode) in (10, 11, 12):
        barcode_temp = barcode.zfill(12)
        barcode_check_digit = openfoodfacts.barcode.calculate_check_digit(barcode + "0")
        barcode_temp = barcode_temp + barcode_check_digit
        if barcode_is_valid(barcode_temp):
            return barcode_temp
    return barcode


def normalize_language_code(language_code: str | None) -> str | None:
    """
    OFF expects 2-letter language codes
    e.g. "fr" -> "fr", "nl_BE" -> "nl", "pt-BR" -> "pt"

    :return: the 2-letter language code, or None if invalid
    """
    if not language_code:
        return None
    language_code = re.split(r"[_-]", language_code.strip().lower())[0]
    if re.fullmatch(r"[a-z]{2}", language_code):
        return language_code
    return None


def country_code_to_Country(country_code: str) -> Country:
    try:
        return Country[country_code]
    except KeyError:
        return Country.world


def create_or_update_product_in_off(
    code: str,
    flavor: str = Flavor.off,
    country_code: str = "en",
    owner: str = None,
    update_params: dict = None,
) -> JSONType | None:
    # copy: the countries are converted below
    update_params = dict(update_params or {})
    client = API(
        username=settings.OFF_DEFAULT_USER,
        password=settings.OFF_DEFAULT_PASSWORD,
        user_agent=settings.OFF_USER_AGENT,
        country=country_code_to_Country(country_code),
        flavor=flavor,
        version=APIVersion.v2,
        environment=Environment[settings.ENVIRONMENT],
    )
    countries = update_params.get("countries")
    if countries:
        countries_list = countries.split(",")
        taxonomized_countries_list = [
            COUNTRY_CODE_TO_NAME[country_code_to_Country(country_code)]
            for country_code in countries_list
        ]
        update_params["countries"] = ",".join(taxonomized_countries_list)
    if owner:
        comment = f"[Open Prices, user: {owner}]"
    else:
        comment = "[Open Prices]"
    # code & comment last: they can't be overridden by the update_params
    return client.product.update({**update_params, "code": code, "comment": comment})


def upload_product_image_in_off(
    code: str,
    flavor: str = Flavor.off,
    country_code: str = "en",
    image_data_base64: str = None,
    selected: JSONType | None = None,
) -> JSONType | None:
    client = API(
        user_agent=settings.OFF_USER_AGENT,
        username=settings.OFF_DEFAULT_USER,
        password=settings.OFF_DEFAULT_PASSWORD,
        country=country_code_to_Country(country_code),
        flavor=flavor,
        version=APIVersion.v3,
        environment=Environment[settings.ENVIRONMENT],
    )
    return client.product.upload_image(
        code, image_data_base64=image_data_base64, selected=selected
    )


def get_smoothie_app_version(source: str | None) -> tuple[int | None, int | None]:
    """
    Return the Smoothie app version

    Input: "Smoothie - OpenFoodFacts (4.18.1+1434)...""
    Output: (major, minor) if the request comes from Smoothie app. (None, None) otherwise.  # noqa
    """
    if source and (
        match := re.search(r"^Smoothie - OpenFoodFacts \((\d+)\.(\d+)\.(\d+)", source)
    ):
        smoothie_major = int(match.group(1))
        smoothie_minor = int(match.group(2))
        return smoothie_major, smoothie_minor

    return None, None


def is_smoothie_app_version_4_20(source: str | None) -> bool:
    """
    Return True if the requests comes from Smoothie app version 4.20.

    Why?
    - Smoothie app version 4.20 has a bug where it sets the
    `Proof.ready_for_price_tag_validation` flag to True when
    uploading price tag proofs, even when it should not be set.
    see https://github.com/openfoodfacts/smooth-app/pull/6794
    """
    smoothie_version = get_smoothie_app_version(source)
    return smoothie_version == (4, 20)


def is_smoothie_app_version_leq_4_20(source: str | None) -> bool:
    """
    Return True if the requests comes from Smoothie app version <= 4.20.

    Why?
    - Smoothie app version <= 4.20: for the proof upload request we need to
    return HTTP 200 instead of 201, if not the user's background task fails.
    see https://github.com/openfoodfacts/smooth-app/issues/6855#issuecomment-3265072440  # noqa
    """
    smoothie_version = get_smoothie_app_version(source)
    return smoothie_version[0] is not None and (smoothie_version <= (4, 20))
