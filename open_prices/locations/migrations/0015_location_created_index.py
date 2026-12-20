from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    # CREATE INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the locations table
    atomic = False

    dependencies = [
        ("locations", "0014_location_old_indexes"),
    ]

    operations = [
        AddIndexConcurrently(
            model_name="location",
            index=models.Index(fields=["created"], name="locations_created_idx"),
        ),
    ]
