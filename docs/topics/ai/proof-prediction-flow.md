# Proof Prediction Flow

This document maps prediction-related operations for both proof and price tag creation.

## Simplified overview

### Price tag proofs

```mermaid
graph LR
    A["Proof.save()<br/>(type = price tag)"] --> B["Async tasks via django-q<br/>(in parallel)"]
    B --> C["OCR"]
    B --> D["Type classification<br/>(Triton)"]
    B --> E["Price tag detection<br/>(Triton)"]
    E --> F["PriceTag.create<br/>(one per detection)"]
    F --> G["PriceTag.save()"]
    G --> H["Async tasks via django-q<br/>(in parallel)"]
    H --> I["Classification<br/>(Triton)"]
    H --> J["Extraction<br/>(Gemini)"]
```

### Receipt proofs

```mermaid
graph LR
    A["Proof.save()<br/>(type = receipt)"] --> B["Async tasks via django-q<br/>(in parallel)"]
    B --> C["OCR"]
    B --> D["Type classification<br/>(Triton)"]
    B --> E["Receipt anonymization<br/>(LLM)"]
    B --> F["Receipt extraction<br/>(Gemini)"]
    F --> G["ReceiptItem.create<br/>(once proof is not a draft)"]
    A -->|"proof finalized<br/>(draft → not draft)"| G
```

## Detailed flow

```mermaid
graph TD
    A["Proof.save()"] -->|"post_save signal"| B["proof_post_create_run_ocr<br/><b>ASYNC TASK via django-q</b>"]
    A -->|"post_save signal"| E["proof_post_create_run_type_classification<br/><b>ASYNC TASK via django-q</b>"]
    A -->|"post_save signal<br/>proof.type == TYPE_PRICE_TAG"| G["proof_post_create_run_price_tag_detection<br/><b>ASYNC TASK via django-q</b>"]
    A -->|"post_save signal<br/>proof.type == TYPE_RECEIPT and proof.draft<br/>and proof.ready_for_llm_processing"| M["proof_post_create_run_receipt_anonymization<br/><b>ASYNC TASK via django-q</b>"]
    A -->|"post_save signal<br/>proof.type == TYPE_RECEIPT<br/>and proof.ready_for_llm_processing"| J["proof_post_create_run_receipt_extraction<br/><b>ASYNC TASK via django-q</b>"]

    B --> B1["fetch_and_save_ocr_data"]

    E --> E0["run_and_save_proof_type_prediction"]
    E0 --> E1["predict_proof_type<br/>Triton model"]
    E1 --> E2["ProofPrediction.create<br/>type=CLASSIFICATION"]

    G --> G0["run_and_save_price_tag_detection"]
    G0 --> G1["detect_price_tags<br/>Triton model"]
    G1 --> G2["ProofPrediction.create<br/>type=OBJECT_DETECTION"]
    G2 --> G3["create_price_tags_from_proof_prediction"]
    G3 --> G4["FOR EACH detection (score >= threshold):<br/>PriceTag.create(created_by=None)"]
    G4 --> K
    H --> H1["extract_from_price_tag<br/>Gemini API"]
    H1 --> H2["PriceTagPrediction.create<br/>type=PRICE_TAG_EXTRACTION"]

    M --> M0["run_and_save_receipt_anonymization_prediction"]
    M0 --> M1["anonymize_receipt<br/>OCR + LLM"]
    M1 --> M2["ProofPrediction.create<br/>type=RECEIPT_ANONYMIZATION"]

    J --> J0["run_and_save_receipt_extraction_prediction"]
    J0 --> J1["extract_from_receipt<br/>Gemini API"]
    J1 --> J2["ProofPrediction.create<br/>type=RECEIPT_EXTRACTION<br/>(+ predicted_locations)"]
    J2 --> J3["create_receipt_items_if_missing<br/>(skipped while the proof is a draft,<br/>or if already created)"]
    J3 --> J4["FOR EACH item:<br/>ReceiptItem.create<br/>(enriched with the proof location)"]

    A -->|"post_save signal (update)<br/>proof.type == TYPE_RECEIPT and not proof.draft"| N["proof_post_save_create_receipt_items_non_draft_proof"]
    N --> J3

    K["PriceTag.save()<br/>(automatic or manual)"] -->|"post_save signal"| L["price_tag_post_create_run_ml_models<br/><b>ASYNC TASKS via django-q</b>"]
    L --> L1["run_and_save_price_tag_classification_from_id"]
    L -->|"proof.ready_for_llm_processing"| L2["run_and_save_price_tag_extraction_from_id"]
    L1 --> G5["run_and_save_price_tag_classification"]
    G5 --> G6["PriceTagPrediction.create<br/>type=PRICE_TAG_CLF"]
    L2 --> H["run_and_save_price_tag_extraction"]

    style A stroke:#2ecc71,stroke-width:3px
    style B stroke:#e74c3c,stroke-width:3px
    style B1 stroke:#2ecc71,stroke-width:3px
    style E stroke:#e74c3c,stroke-width:3px
    style E0 stroke:#2ecc71,stroke-width:3px
    style E1 stroke:#2ecc71,stroke-width:3px
    style E2 stroke:#2ecc71,stroke-width:3px
    style G stroke:#e74c3c,stroke-width:3px
    style G0 stroke:#2ecc71,stroke-width:3px
    style G1 stroke:#2ecc71,stroke-width:3px
    style G2 stroke:#2ecc71,stroke-width:3px
    style G3 stroke:#2ecc71,stroke-width:3px
    style G4 stroke:#2ecc71,stroke-width:3px
    style G5 stroke:#2ecc71,stroke-width:3px
    style G6 stroke:#2ecc71,stroke-width:3px
    style H stroke:#2ecc71,stroke-width:3px
    style H1 stroke:#2ecc71,stroke-width:3px
    style H2 stroke:#2ecc71,stroke-width:3px
    style J stroke:#e74c3c,stroke-width:3px
    style J0 stroke:#2ecc71,stroke-width:3px
    style J1 stroke:#2ecc71,stroke-width:3px
    style J2 stroke:#2ecc71,stroke-width:3px
    style J3 stroke:#2ecc71,stroke-width:3px
    style J4 stroke:#2ecc71,stroke-width:3px
    style N stroke:#2ecc71,stroke-width:3px
    style M stroke:#e74c3c,stroke-width:3px
    style M0 stroke:#2ecc71,stroke-width:3px
    style M1 stroke:#2ecc71,stroke-width:3px
    style M2 stroke:#2ecc71,stroke-width:3px
    style K stroke:#2ecc71,stroke-width:3px
    style L stroke:#e74c3c,stroke-width:3px
    style L1 stroke:#2ecc71,stroke-width:3px
    style L2 stroke:#2ecc71,stroke-width:3px
```

## Notes

- Green border: synchronous execution.
- Red border: asynchronous execution (django-q task).
- Each proof ML model has its own `post_save` signal (on creation only), which checks the proof type (and draft status) before queuing its task. Each task opens the proof image itself (skipped if the file is missing or not a supported image type).
- Receipt items are created from the receipt extraction once the proof is not a draft, and only once (`receipt_items_created_at` is then set in the prediction data, so that deleted items are not created again): at the end of the extraction, or when a draft proof is finalized, whichever comes last. Draft proofs have no location yet, which is needed to enrich the items (product codes from the existing prices of the location, organic-only shops).
- Price tags created automatically (from a proof detection) and manually (by a user) go through the same `post_save` signal, which runs classification and extraction in parallel (one task per price tag).
- When a price tag bounding box is updated (API), the extraction is run again (`update_price_tag_extraction`).
- The LLM models (receipt anonymization & extraction, price tag extraction & re-extraction) are skipped if the user opted out (`proof.ready_for_llm_processing` is `False`): the functions running them also check it. See [LLM opt-out](README.md#llm-opt-out).

## Configuration

- `ENABLE_ML_PREDICTIONS`
- `ENABLE_OCR`
