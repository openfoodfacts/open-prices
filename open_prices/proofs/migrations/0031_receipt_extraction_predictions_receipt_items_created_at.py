from django.db import migrations

# Flag the existing receipt extraction predictions (of non-draft proofs): their
# receipt items were already created (or were not supported yet), they must not
# be created again (see create_receipt_items_if_missing). Draft proofs are
# skipped: their items are created once they are finalized.
FLAG_RECEIPT_EXTRACTION_PREDICTIONS_SQL = """
UPDATE proof_predictions
SET data = COALESCE(proof_predictions.data, '{}'::jsonb)
    || jsonb_build_object('receipt_items_created_at', to_jsonb(now()))
FROM proofs
WHERE proof_predictions.proof_id = proofs.id
    AND proof_predictions.type = 'RECEIPT_EXTRACTION'
    AND proofs.draft = false
    AND NOT COALESCE(proof_predictions.data, '{}'::jsonb) ? 'receipt_items_created_at'
"""

UNFLAG_RECEIPT_EXTRACTION_PREDICTIONS_SQL = """
UPDATE proof_predictions
SET data = data - 'receipt_items_created_at'
WHERE type = 'RECEIPT_EXTRACTION'
"""


class Migration(migrations.Migration):
    dependencies = [
        ("proofs", "0030_alter_pricetagprediction_type_and_more"),
    ]

    operations = [
        migrations.RunSQL(
            FLAG_RECEIPT_EXTRACTION_PREDICTIONS_SQL,
            reverse_sql=UNFLAG_RECEIPT_EXTRACTION_PREDICTIONS_SQL,
        ),
    ]
