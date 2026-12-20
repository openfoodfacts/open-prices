from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    # CREATE INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the prices table
    atomic = False

    dependencies = [
        ("prices", "0021_price_old_indexes"),
    ]

    operations = [
        AddIndexConcurrently(
            model_name="price",
            index=models.Index(fields=["created"], name="prices_created_idx"),
        ),
    ]
