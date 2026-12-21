from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    # CREATE INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the (large) products table
    atomic = False

    dependencies = [
        ("products", "0010_product_creator"),
    ]

    operations = [
        AddIndexConcurrently(
            model_name="product",
            index=models.Index(fields=["price_count"], name="products_price_count_idx"),
        ),
    ]
