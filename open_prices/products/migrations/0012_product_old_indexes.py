from django.db import migrations

# The old indexes of the SQLAlchemy era (ix_*), unknown to Django:
# - ix_products_id: duplicate of the primary key
# - ix_products_code: unique index, replaced by Django's products_code_key
#   constraint (code = models.CharField(unique=True)), created first below
# - ix_products_price_count: replaced by products_price_count_idx (0011)
# - ix_products_categories_tags, ix_products_labels_tags & ix_products_brands_tags:
#   never used (3.3 GB on prod)
# They only exist on the old databases (prod & staging): IF EXISTS
OLD_INDEXES = [
    "ix_products_id",
    "ix_products_code",
    "ix_products_price_count",
    "ix_products_categories_tags",
    "ix_products_labels_tags",
    "ix_products_brands_tags",
]


class Migration(migrations.Migration):
    # CREATE/DROP INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the (large) products table
    atomic = False

    dependencies = [
        ("products", "0011_product_price_count_index"),
    ]

    # create the unique constraint first, then drop the old indexes
    # (the code stays unique at every step)
    # on the databases created by Django, products_code_key already exists:
    # the first 2 operations do nothing (and their reverse is a noop)
    operations = [
        migrations.RunSQL(
            'CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS "products_code_key" ON "products" ("code");',
            reverse_sql=migrations.RunSQL.noop,
        ),
        migrations.RunSQL(
            """
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint
                    WHERE conname = 'products_code_key' AND conrelid = 'products'::regclass
                ) THEN
                    ALTER TABLE "products" ADD CONSTRAINT "products_code_key" UNIQUE USING INDEX "products_code_key";
                END IF;
            END
            $$;
            """,
            reverse_sql=migrations.RunSQL.noop,
        ),
    ] + [
        migrations.RunSQL(
            f'DROP INDEX CONCURRENTLY IF EXISTS "{index_name}";',
            reverse_sql=migrations.RunSQL.noop,
        )
        for index_name in OLD_INDEXES
    ]
