import enum

TYPE_PRICE_TAG = "PRICE_TAG"
TYPE_RECEIPT = "RECEIPT"
TYPE_GDPR_REQUEST = "GDPR_REQUEST"
TYPE_SHOP_IMPORT = "SHOP_IMPORT"

TYPE_LIST = [TYPE_PRICE_TAG, TYPE_RECEIPT, TYPE_GDPR_REQUEST, TYPE_SHOP_IMPORT]
TYPE_CHOICES = [(key, key) for key in TYPE_LIST]

# Upload: allowed image formats (detected by Pillow from the file content,
# the content type sent by the client is ignored)
# HEIF: HEIC/HEIF photos (iPhones, some Android phones), opened by pillow-heif
IMAGE_FORMAT_LIST = ["JPEG", "PNG", "WEBP", "HEIF", "AVIF"]
# Formats converted to WebP before being stored: lighter files, without
# metadata (EXIF: GPS position...), displayed by all browsers (HEIF, AVIF)
# MPO: multi-picture JPEG, taken by many phones (opened by the JPEG plugin)
IMAGE_FORMAT_CONVERT_TO_WEBP_LIST = ["JPEG", "MPO", "PNG", "HEIF", "AVIF"]
# Pillow format -> (extension, mimetype), for the formats stored as is
IMAGE_FORMAT_EXTENSION_MIMETYPE = {
    "WEBP": (".webp", "image/webp"),
}
# Max size of an uploaded image, checked before decoding it (RAM usage:
# ~360 MB for an RGB image of this size). Above the 108 MP photos of some phones
IMAGE_MAX_MEGAPIXELS = 120
# WebP files made of exactly these chunks, in this order, are stored as is:
# the image (VP8: lossy, VP8L: lossless), alone or in the extended format
# (VP8X) with a color profile (ICCP) and/or transparency (ALPH, lossy only).
# The others (EXIF & XMP metadata, animation, unknown or repeated chunks)
# are converted like the other formats
IMAGE_WEBP_CLEAN_LAYOUT_LIST = [
    (b"VP8 ",),
    (b"VP8L",),
    (b"VP8X", b"VP8 "),
    (b"VP8X", b"VP8L"),
    (b"VP8X", b"ICCP", b"VP8 "),
    (b"VP8X", b"ICCP", b"VP8L"),
    (b"VP8X", b"ALPH", b"VP8 "),
    (b"VP8X", b"ICCP", b"ALPH", b"VP8 "),
]
# Conversion to WebP
IMAGE_WEBP_QUALITY = 80
IMAGE_WEBP_MAX_SIZE = 16383  # max width & height of a WebP image
# Above this size, the conversion uses a faster compression method (files
# ~15% bigger): the default one gets very slow on huge images (measured:
# 17s instead of 2s for 108 megapixels)
IMAGE_WEBP_FAST_METHOD_MIN_MEGAPIXELS = 50
IMAGE_WEBP_FAST_METHOD = 2  # Pillow default: 4
# PDF: converted to a single WebP image (pages one below the other)
PDF_MAX_PAGE_COUNT = 10
PDF_RENDER_DPI = 200
PDF_IMAGE_MAX_WIDTH = 2000
# limits of the process rendering the PDF (a small file can use GBs of RAM)
PDF_RENDER_MAX_MEMORY_MB = 1024
PDF_RENDER_TIMEOUT_SECONDS = 15

# SINGLE_SHOP: same location, date & currency
TYPE_GROUP_SINGLE_SHOP = "SINGLE_SHOP"
TYPE_GROUP_SINGLE_SHOP_LIST = [TYPE_PRICE_TAG, TYPE_RECEIPT, TYPE_SHOP_IMPORT]
# MULTIPLE_SHOP
TYPE_GROUP_MULTIPLE_SHOP = "MULTIPLE_SHOP"
TYPE_GROUP_MULTIPLE_SHOP_LIST = [TYPE_GDPR_REQUEST]
# ALLOW_ANY_USER_PRICE_ADD
TYPE_GROUP_ALLOW_ANY_USER_PRICE_ADD = "ALLOW_ANY_USER_PRICE_ADD"
TYPE_GROUP_ALLOW_ANY_USER_PRICE_ADD_LIST = [TYPE_PRICE_TAG]
# COMMUNITY
TYPE_GROUP_COMMUNITY = "COMMUNITY"
TYPE_GROUP_COMMUNITY_LIST = [TYPE_PRICE_TAG, TYPE_SHOP_IMPORT]
# CONSUMPTION: extra fields
TYPE_GROUP_CONSUMPTION = "CONSUMPTION"
TYPE_GROUP_CONSUMPTION_LIST = [TYPE_RECEIPT, TYPE_GDPR_REQUEST]
TYPE_GROUP_LIST = [
    TYPE_GROUP_SINGLE_SHOP,
    TYPE_GROUP_MULTIPLE_SHOP,
    TYPE_GROUP_ALLOW_ANY_USER_PRICE_ADD,
    TYPE_GROUP_COMMUNITY,
    TYPE_GROUP_CONSUMPTION,
]

PROOF_PREDICTION_OBJECT_DETECTION_TYPE = "OBJECT_DETECTION"
PROOF_PREDICTION_CLASSIFICATION_TYPE = "CLASSIFICATION"
PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE = "RECEIPT_EXTRACTION"
PROOF_PREDICTION_RECEIPT_ANONYMIZATION_TYPE = "RECEIPT_ANONYMIZATION"
PROOF_PREDICTION_LIST = [
    PROOF_PREDICTION_OBJECT_DETECTION_TYPE,
    PROOF_PREDICTION_CLASSIFICATION_TYPE,
    PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE,
    PROOF_PREDICTION_RECEIPT_ANONYMIZATION_TYPE,
]

PROOF_PREDICTION_TYPE_CHOICES = [(key, key) for key in PROOF_PREDICTION_LIST]

PRICE_TAG_EXTRACTION_TYPE = "PRICE_TAG_EXTRACTION"
PRICE_TAG_CLASSIFICATION_TYPE = "PRICE_TAG_CLF"

PRICE_TAG_PREDICTION_TYPE_CHOICES = [
    (PRICE_TAG_EXTRACTION_TYPE, PRICE_TAG_EXTRACTION_TYPE),
    (PRICE_TAG_CLASSIFICATION_TYPE, PRICE_TAG_CLASSIFICATION_TYPE),
]


class PriceTagStatus(enum.IntEnum):
    deleted = 0
    linked_to_price = 1
    not_readable = 2
    truncated = 3
    not_price_tag = 4
    no_barcode = 5
    other = 10


PRICE_TAG_STATUS_CHOICES = [(item.value, item.name) for item in PriceTagStatus]

PRICE_TAG_PREDICTION_TAG_BARCODE_VALID = "prediction-barcode-valid"
PRICE_TAG_PREDICTION_TAG_PRODUCT_EXISTS = "prediction-product-exists"
PRICE_TAG_PREDICTION_TAG_CATEGORY_TAG_VALID = "prediction-category-tag-valid"


class ReceiptItemStatus(enum.IntEnum):
    deleted = 0
    linked_to_price = 1


RECEIPT_ITEM_STATUS_CHOICES = [(item.value, item.name) for item in ReceiptItemStatus]
