from django.contrib import admin
from django_q.admin import ScheduleAdmin
from django_q.models import Schedule


class ReadOnlyAdminMixin:
    """
    Mixin to make a Django admin model read-only
    """

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# Django Q schedules are defined in the code (see common/tasks.py), and synced
# on startup: read-only in the admin (any change would be overwritten anyway)
admin.site.unregister(Schedule)


@admin.register(Schedule)
class ReadOnlyScheduleAdmin(ReadOnlyAdminMixin, ScheduleAdmin):
    pass
