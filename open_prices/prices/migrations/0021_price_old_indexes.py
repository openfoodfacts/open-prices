from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models

# The old indexes of the SQLAlchemy era (ix_*), unknown to Django:
# - ix_prices_id: duplicate of the primary key
# - ix_prices_product_code: replaced by prices_product_code_idx (0019)
# - ix_prices_category_tag & ix_prices_location_osm_id: recreated below
# They only exist on the old databases (prod & staging): IF EXISTS
OLD_INDEXES = [
    "ix_prices_id",
    "ix_prices_product_code",
    "ix_prices_category_tag",
    "ix_prices_location_osm_id",
]


class Migration(migrations.Migration):
    # CREATE/DROP INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the prices table
    atomic = False

    dependencies = [
        ("prices", "0020_price_fk_indexes"),
    ]

    # create the new indexes first, then drop the old ones (no window without index)
    operations = [
        AddIndexConcurrently(
            model_name="price",
            index=models.Index(fields=["category_tag"], name="prices_category_tag_idx"),
        ),
        AddIndexConcurrently(
            model_name="price",
            index=models.Index(
                fields=["location_osm_id"], name="prices_location_osm_id_idx"
            ),
        ),
    ] + [
        migrations.RunSQL(
            f'DROP INDEX CONCURRENTLY IF EXISTS "{index_name}";',
            reverse_sql=migrations.RunSQL.noop,
        )
        for index_name in OLD_INDEXES
    ]
