from django.core.management.base import BaseCommand

from open_prices.common.tasks import sync_task_schedules


class Command(BaseCommand):
    help = "Sync the Django Q schedules with the ones defined in the code (common/tasks.py). Run at each deploy (make sync-task-schedules)."

    def handle(self, *args, **options) -> None:  # type: ignore
        sync_task_schedules()
