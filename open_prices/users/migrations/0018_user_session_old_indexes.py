from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models

# The old indexes of the SQLAlchemy era (ix_*), unknown to Django:
# - ix_users_user_id & ix_sessions_id: duplicates of the primary keys
# - ix_users_price_count: recreated below (Meta.indexes)
# - ix_sessions_token: unique index, replaced by Django's sessions_token_key
#   constraint (token = models.CharField(unique=True)), created first below
# - ix_sessions_user_id: replaced by Django's foreign key index, created first below
# They only exist on the old databases (prod & staging): IF EXISTS
OLD_INDEXES = [
    "ix_users_user_id",
    "ix_users_price_count",
    "ix_sessions_id",
    "ix_sessions_token",
    "ix_sessions_user_id",
]


class Migration(migrations.Migration):
    # CREATE/DROP INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the users & sessions tables
    atomic = False

    dependencies = [
        ("users", "0017_user_location_type_osm_city_count_and_more"),
    ]

    # create the new indexes & constraint first, then drop the old indexes
    # (no window without index, the token stays unique at every step)
    # on the databases created by Django, sessions_user_id_05e26f4a and
    # sessions_token_key already exist (same names as Django's):
    # the RunSQL operations creating them do nothing (and their reverse is a noop)
    operations = [
        AddIndexConcurrently(
            model_name="user",
            index=models.Index(fields=["price_count"], name="users_price_count_idx"),
        ),
        migrations.RunSQL(
            'CREATE INDEX CONCURRENTLY IF NOT EXISTS "sessions_user_id_05e26f4a" ON "sessions" ("user_id");',
            reverse_sql=migrations.RunSQL.noop,
        ),
        migrations.RunSQL(
            'CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS "sessions_token_key" ON "sessions" ("token");',
            reverse_sql=migrations.RunSQL.noop,
        ),
        migrations.RunSQL(
            """
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint
                    WHERE conname = 'sessions_token_key' AND conrelid = 'sessions'::regclass
                ) THEN
                    ALTER TABLE "sessions" ADD CONSTRAINT "sessions_token_key" UNIQUE USING INDEX "sessions_token_key";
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
