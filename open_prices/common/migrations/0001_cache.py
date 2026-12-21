from django.core.management import call_command
from django.db import migrations


def create_cache_table(apps, schema_editor):
    # the table of the database cache (see CACHES in settings)
    call_command("createcachetable")


class Migration(migrations.Migration):
    dependencies = []

    operations = [
        migrations.RunPython(
            create_cache_table, reverse_code=migrations.RunPython.noop
        ),
    ]
