from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models

# The old indexes of the SQLAlchemy era (ix_*), unknown to Django:
# - ix_proofs_id: duplicate of the primary key
# - ix_proofs_mimetype: never used
# - ix_proofs_owner, ix_proofs_created & ix_proofs_price_count: recreated below
# They only exist on the old databases (prod & staging): IF EXISTS
OLD_INDEXES = [
    "ix_proofs_id",
    "ix_proofs_mimetype",
    "ix_proofs_owner",
    "ix_proofs_created",
    "ix_proofs_price_count",
]
NEW_INDEXES = [
    ("owner", "proofs_owner_idx"),
    ("created", "proofs_created_idx"),
    ("price_count", "proofs_price_count_idx"),
]


class Migration(migrations.Migration):
    # CREATE/DROP INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the proofs table
    atomic = False

    dependencies = [
        ("proofs", "0034_proof_location_id_index"),
    ]

    # create the new indexes first, then drop the old ones (no window without index)
    operations = [
        AddIndexConcurrently(
            model_name="proof",
            index=models.Index(fields=[field], name=index_name),
        )
        for field, index_name in NEW_INDEXES
    ] + [
        migrations.RunSQL(
            f'DROP INDEX CONCURRENTLY IF EXISTS "{index_name}";',
            reverse_sql=migrations.RunSQL.noop,
        )
        for index_name in OLD_INDEXES
    ]
