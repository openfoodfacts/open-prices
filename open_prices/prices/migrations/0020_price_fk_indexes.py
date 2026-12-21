from django.db import migrations

# The prices table was created before Django (SQLAlchemy era), and the Django
# 0001_initial migration was faked: the foreign key indexes Django creates
# by default are missing on the existing databases (prod & staging).
# - same index names as Django's: does nothing on the databases created by Django
# - not AddIndex: Django already thinks these indexes exist (it would duplicate them)
# - noop reverse: the indexes are part of Django's own schema
FK_INDEXES = [
    ("prices_location_id_a36ae880", "location_id"),
    ("prices_product_id_d8374f06", "product_id"),
    ("prices_proof_id_09bc508f", "proof_id"),
]


class Migration(migrations.Migration):
    # CREATE INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the prices table
    atomic = False

    dependencies = [
        ("prices", "0019_price_product_code_index"),
    ]

    operations = [
        migrations.RunSQL(
            f'CREATE INDEX CONCURRENTLY IF NOT EXISTS "{index_name}" ON "prices" ("{column}");',
            reverse_sql=migrations.RunSQL.noop,
        )
        for index_name, column in FK_INDEXES
    ]
