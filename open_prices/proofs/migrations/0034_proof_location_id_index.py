from django.db import migrations

# The proofs table was created before Django (SQLAlchemy era), and the Django
# 0001_initial migration was faked: the location foreign key index Django creates
# by default is missing on the existing databases (prod & staging).
# - same index name as Django's: does nothing on the databases created by Django
# - not AddIndex: Django already thinks this index exists (it would duplicate it)
# - noop reverse: the index is part of Django's own schema


class Migration(migrations.Migration):
    # CREATE INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the proofs table
    atomic = False

    dependencies = [
        ("proofs", "0033_alter_receiptitem_predicted_data_and_more"),
    ]

    operations = [
        migrations.RunSQL(
            'CREATE INDEX CONCURRENTLY IF NOT EXISTS "proofs_location_id_55a15ed5" ON "proofs" ("location_id");',
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
