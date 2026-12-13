from django.core.management.base import BaseCommand

from open_prices.users.models import User


class Command(BaseCommand):
    help = "Update the User count fields (except badge_count)."

    def handle(self, *args, **options) -> str:  # type: ignore
        updated_count, challenge_count_updated_count = User.update_task()
        # returned: printed, and stored as the task result when run by Django Q
        # 2 separate passes (a user can be in both): not summed
        return (
            f"{updated_count} users with updated counts, "
            f"{challenge_count_updated_count} with an updated challenge_count"
        )
