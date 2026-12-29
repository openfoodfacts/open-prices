# API changelog

## Open Prices release 1.121.0 (2026-11-24)

`GET /api/v1/prices` gained two query parameters for filtering prices by tags on the product:

- `product__brands_tags__contains` filters by brand tag, for example `?product__brands_tags__contains=rigoni-di-asiago`. Use the brand tag exactly as stored, including any `xx:` prefix ([brand tag formats](https://github.com/openfoodfacts/open-prices/issues/1609)).
- `product__labels_tags__contains` filters by product label tag, for example `?product__labels_tags__contains=en:organic`. The existing `labels_tags__contains` filters the price's own labels.

[Release comparison](https://github.com/openfoodfacts/open-prices/compare/v1.120.0...v1.121.0)
