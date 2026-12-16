from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models

# The old indexes of the SQLAlchemy era (ix_*), unknown to Django:
# - ix_locations_id: duplicate of the primary key
# - ix_locations_price_count: recreated below
# They only exist on the old databases (prod & staging): IF EXISTS
OLD_INDEXES = [
    "ix_locations_id",
    "ix_locations_price_count",
]


class Migration(migrations.Migration):
    # CREATE/DROP INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the locations table
    atomic = False

    dependencies = [
        ("locations", "0013_historicallocation_tags_location_tags"),
    ]

    # create the new index first, then drop the old ones (no window without index)
    operations = [
        AddIndexConcurrently(
            model_name="location",
            index=models.Index(
                fields=["price_count"], name="locations_price_count_idx"
            ),
        ),
    ] + [
        migrations.RunSQL(
            f'DROP INDEX CONCURRENTLY IF EXISTS "{index_name}";',
            reverse_sql=migrations.RunSQL.noop,
        )
        for index_name in OLD_INDEXES
    ]
