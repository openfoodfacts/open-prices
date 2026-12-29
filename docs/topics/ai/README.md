# AI & Machine Learning

Documentation on the machine learning models and prediction pipelines used in Open Prices.

| Model | What it does | Runs on | Provider | Stored as | More info |
|---|---|---|---|---|---|
| OCR | extracts the text of the image | every proof | Google Cloud Vision | `.json.gz` file next to the image | unused |
| Proof classification | predicts the proof type (price tag, receipt...) | every proof | Triton (`price_proof_classification`) | `ProofPrediction` (`CLASSIFICATION`) | [Hugging Face](https://huggingface.co/openfoodfacts/price-proof-classification) |
| Price tag detection | detects price tags on the image, and creates a `PriceTag` for each one | `PRICE_TAG` proofs | Triton (`price_tag_detection`) | `ProofPrediction` (`OBJECT_DETECTION`) | [Hugging Face](https://huggingface.co/openfoodfacts/price-tag-detection) |
| Price tag classification | predicts the price tag quality (invalid, medium, high) | each price tag | Triton (`price_tag_classification`) | `PriceTagPrediction` (`PRICE_TAG_CLF`) | [Hugging Face](https://huggingface.co/openfoodfacts/price-tag-classification) |
| Price tag extraction | extracts the product, price, discount... (crop resized to 1024px, not compressed again) | each price tag (including invalid ones, temporarily) | Gemini | `PriceTagPrediction` (`PRICE_TAG_EXTRACTION`) | |
| Price tag extraction (WIP) | same as above, with a fine-tuned Qwen3 model (to replace Gemini) | | | | WIP, not integrated yet. [Hugging Face](https://huggingface.co/openfoodfacts/price-tag-extractor) |
| Receipt extraction | extracts the shop, date, total, printed article count & items (schema 2.2, image resized to 2048px, not compressed again, & sent with the `ULTRA_HIGH` media resolution if tall (height/width ≥ 2.5): long receipts are hard to read otherwise). Then suggests locations (`predicted_locations`: the locations of the user's previous receipts, ranked by similarity with the extracted shop name & address), and creates the receipt items (for draft proofs: once finalized) | `RECEIPT` proofs | Gemini | `ProofPrediction` (`RECEIPT_EXTRACTION`) | [Benchmark](https://github.com/openfoodfacts/open-prices/wiki/Benchmark-receipt-metadata-prediction) |
| Receipt anonymization | detects personal info (names, fidelity card ids) to hide with black boxes | `RECEIPT` proofs (draft only) | PaddleOCR + LLM (OpenAI-compatible API) | `ProofPrediction` (`RECEIPT_ANONYMIZATION`), deleted once the proof is no longer a draft | |

All models run asynchronously (Django Q tasks) when a proof is created (or when a price tag is added manually). They can be disabled with `ENABLE_ML_PREDICTIONS` (proofs & price tags, disabled by default in local dev), and OCR with `ENABLE_OCR`. The `run_ml_models` command ignores these settings.

## LLM opt-out

Users can choose that their proofs are not processed by the LLMs (external providers): the `Proof.ready_for_llm_processing` field, set by the client on upload (default: `True`, can't be changed afterwards).

- When `False`, the LLM models are skipped: receipt extraction, receipt anonymization & price tag extraction (also the re-extraction when a price tag bounding box is updated, and the `run_ml_models` command). The functions running them also check the field. Our own models (Triton) still run
- Draft proofs (AI-assisted upload) can't be uploaded with `ready_for_llm_processing=false`
- `ready_for_price_tag_validation` can't be set either: the community validation relies on the price tag extraction

The code lives in `open_prices/proofs/ml/` (and [openfoodfacts-python](https://github.com/openfoodfacts/openfoodfacts-python))

## Providers

- **Triton**: [NVIDIA Triton Inference Server](https://github.com/triton-inference-server/server), self-hosted by Open Food Facts. It serves our own computer vision models (proof classification, price tag detection & classification). Configured with `TRITON_URI`
- **Gemini**: Google's LLM, called through its API to extract structured data (price tags & receipts). We plan to switch to an alternate LLM soon
- **Google Cloud Vision**: Google's OCR API
- **PaddleOCR**: OCR model, used with an LLM (through an OpenAI-compatible API) for receipt anonymization

## Pages

- **[Proof Prediction Flow](proof-prediction-flow.md)** - Map of sync/async operations when a proof is created, covering type classification, price tag detection, extraction, and receipt processing
