from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    # CREATE INDEX CONCURRENTLY can't run inside a transaction,
    # but it doesn't block writes on the users table
    atomic = False

    dependencies = [
        ("users", "0018_user_session_old_indexes"),
    ]

    operations = [
        AddIndexConcurrently(
            model_name="user",
            index=models.Index(fields=["created"], name="users_created_idx"),
        ),
    ]
