from django.core.management.base import BaseCommand

from open_prices.common.scheduled_commands import sync_scheduled_commands


class Command(BaseCommand):
    help = "Sync the Django Q schedules with the scheduled commands defined in the code (common/scheduled_commands.py). Run at each deploy (make sync-scheduled-commands)."

    def handle(self, *args, **options) -> None:  # type: ignore
        sync_scheduled_commands()
