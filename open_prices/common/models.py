from django.db import models


class Cache(models.Model):
    """
    The table of Django's database cache (see CACHES in settings),
    created by createcachetable: unmanaged model, only for the admin
    https://docs.djangoproject.com/en/5.0/topics/cache/#database-caching
    """

    cache_key = models.CharField(primary_key=True, max_length=255)
    value = models.TextField()  # pickled data (base64)
    expires = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "cache"
        verbose_name = "Cache entry"
        verbose_name_plural = "Cache entries"
