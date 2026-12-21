from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    # CREATE INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the prices table
    atomic = False

    dependencies = [
        ("prices", "0018_price_per_liter"),
    ]

    operations = [
        AddIndexConcurrently(
            model_name="price",
            index=models.Index(fields=["product_code"], name="prices_product_code_idx"),
        ),
    ]
