from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("common", "0001_cache"),
    ]

    operations = [
        # unmanaged model on the cache table, for the admin
        migrations.CreateModel(
            name="Cache",
            fields=[
                (
                    "cache_key",
                    models.CharField(max_length=255, primary_key=True, serialize=False),
                ),
                ("value", models.TextField()),
                ("expires", models.DateTimeField()),
            ],
            options={
                "verbose_name": "Cache entry",
                "verbose_name_plural": "Cache entries",
                "db_table": "cache",
                "managed": False,
            },
        ),
    ]
