# Data

Depending on your needs, there are different ways to access the Open Prices data

## API

see [API](API.md)

The API is rate limited (see [API](API.md)): for bulk needs, use the Hugging Face dataset or the exports below.

## Hugging Face

Parquet dataset on Hugging Face: [https://huggingface.co/datasets/openfoodfacts/open-prices](https://huggingface.co/datasets/openfoodfacts/open-prices)

## Exports

gzipped JSONL dumps:

* [prices](https://prices.openfoodfacts.org/data/prices.jsonl.gz)
* [proofs](https://prices.openfoodfacts.org/data/proofs.jsonl.gz)
* [locations](https://prices.openfoodfacts.org/data/locations.jsonl.gz)
* [products](https://prices.openfoodfacts.org/data/products.jsonl.gz) (only products with at least one price)

These files are regenerated daily by the `export_public_data` command, see the [export script](https://github.com/openfoodfacts/open-prices/blob/main/open_prices/common/export_data.py).

To load these exports into a development database, see [Import public data](import-data.md).

## License

Make sure you comply with the OdBL licence, mentioning the source of your data, and ensuring to avoid combining non free data you can't release legally as open data. Another requirement is contributing back any product you add using this SDK.

## Reuses

see [Reuses](../community/reuses.md)
