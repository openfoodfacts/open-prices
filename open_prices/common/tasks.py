import logging

from django.conf import settings
from django_q.models import Schedule
from django_q.tasks import schedule

from open_prices.badges.models import Badge
from open_prices.challenges.models import Challenge
from open_prices.common.export_data import export_public_data
from open_prices.common.history import history_clean_duplicate_command
from open_prices.locations.models import Location
from open_prices.moderation import rules as moderation_rules
from open_prices.moderation.rules import create_flags_from_price_outliers
from open_prices.prices.models import Price, PriceStatistics5y
from open_prices.products.models import Product
from open_prices.proofs.models import Proof
from open_prices.stats.models import TotalStats
from open_prices.users.models import User

logger = logging.getLogger(__name__)


def update_total_stats_task():
    TotalStats.update_task()


def update_product_counts_task():
    Product.update_task()


def update_user_counts_task():
    User.update_task()


def update_location_counts_task():
    Location.update_task()


def update_price_category_tag_task():
    Price.update_task()


def update_challenge_task():
    Challenge.update_task()


def update_badge_task():
    Badge.update_task()
    User.update_badge_count_task()


def fix_proof_fields_task():
    """
    Proofs uploaded via the (old) mobile app lack location/date/currency fields
    Fill these fields using the proof's prices
    """
    for proof in Proof.objects.with_stats().filter(
        price_count_annotated__gte=1, location=None
    ):
        proof.set_missing_fields_from_prices()


def moderation_tasks():
    moderation_rules.cleanup_products_with_long_barcodes()
    moderation_rules.cleanup_products_with_invalid_barcodes()


def dump_db_task():
    """
    Dump the database as JSONL files to the data directory
    """
    export_public_data()


def proof_draft_cleanup_task():
    """
    Delete draft proofs older than 1 hour.
    """
    deleted_count, _ = Proof.all_objects.draft_to_delete().delete()
    logger.info(f"Deleted {deleted_count} draft proofs")


def history_cleanup_task():
    history_clean_duplicate_command()


def create_flags_from_price_outliers_and_update_view():
    """Create flag associated with detected price outliers, for prices that were
    created the day before.
    Then refresh the `price_statistics_5y` materialized view."""
    logger.info("Running create_flags_from_price_outliers task")
    create_flags_from_price_outliers()
    logger.info("Refreshing materialized view...")
    PriceStatistics5y.refresh_materialized_view()


CRON_SCHEDULES = {
    # daily
    "dump_db_task": ("0 23 * * *", {}),
    "create_flags_from_price_outliers_and_update_view": ("30 0 * * *", {}),
    "fix_proof_fields_task": ("0 1 * * *", {}),
    "moderation_tasks": ("10 1 * * *", {}),
    "history_cleanup_task": ("20 1 * * *", {}),
    "update_challenge_task": ("30 1 * * *", {}),
    "update_user_counts_task": ("0 2 * * *", {}),
    "update_badge_task": ("5 2 * * *", {}),
    "update_total_stats_task": ("10 2 * * *", {}),
    # every start of the week
    "update_price_category_tag_task": ("15 2 * * 1", {}),
    "update_location_counts_task": ("20 2 * * 1", {}),
    "update_product_counts_task": ("30 2 * * 1", {}),
    # every 5 minutes
    "proof_draft_cleanup_task": ("*/5 * * * *", {}),
}

TASK_FUNC_PREFIX = "open_prices.common.tasks."


def get_command_schedules() -> dict[str, tuple[str, list[str]]]:
    """
    Management commands, scheduled with Django Q (run in the qcluster worker)
    {schedule_name: (cron, [command_name, *command_options])}
    (the tasks in CRON_SCHEDULES are being moved here, see #1705)
    """
    command_schedules: dict[str, tuple[str, list[str]]] = {}
    # daily imports of the OxF dumps: disabled in production (the products are
    # kept in sync with the Redis stream, see run_update_listener)
    if settings.ENABLE_IMPORT_OBF_DB_TASK:
        command_schedules["import_product_db_obf"] = (
            "0 15 * * *",
            ["import_product_db", "--flavor=obf"],
        )
    if settings.ENABLE_IMPORT_OPFF_DB_TASK:
        command_schedules["import_product_db_opff"] = (
            "10 15 * * *",
            ["import_product_db", "--flavor=opff"],
        )
    if settings.ENABLE_IMPORT_OPF_DB_TASK:
        command_schedules["import_product_db_opf"] = (
            "20 15 * * *",
            ["import_product_db", "--flavor=opf"],
        )
    if settings.ENABLE_IMPORT_OFF_DB_TASK:
        command_schedules["import_product_db_off"] = (
            "30 15 * * *",
            ["import_product_db", "--flavor=off"],
        )
        # after the OFF import (~1h, the task timeout is 2h)
        command_schedules["import_product_db_off_obsolete"] = (
            "30 17 * * *",
            ["import_product_db", "--flavor=off", "--obsolete"],
        )
    return command_schedules


# (not "django.core.management.call_command": see run_scheduled_command)
COMMAND_FUNC = "open_prices.common.commands.run_scheduled_command"


def sync_schedule(name: str, func: str, cron: str, args=(), kwargs=None) -> None:
    """
    Create the Django Q (cron) schedule, or update its func, cron, args & kwargs
    """
    args = tuple(args)
    kwargs = kwargs or {}
    task_schedule = Schedule.objects.filter(name=name).first()
    if not task_schedule:
        schedule(
            func,
            *args,
            name=name,
            schedule_type=Schedule.CRON,
            cron=cron,
            # wait for the next cron run (instead of running it right away)
            next_run=Schedule(
                schedule_type=Schedule.CRON, cron=cron
            ).calculate_next_run(),
            **kwargs,
        )
        print(f"Task {name} scheduled with cron {cron}")
    elif (
        task_schedule.func != func
        or task_schedule.schedule_type != Schedule.CRON
        or task_schedule.cron != cron
        or (task_schedule.args or str(())) != str(args)
        or task_schedule.kwargs != str(kwargs)
    ):
        task_schedule.func = func
        task_schedule.schedule_type = Schedule.CRON
        task_schedule.cron = cron
        task_schedule.args = str(args)
        task_schedule.kwargs = str(kwargs)
        task_schedule.next_run = task_schedule.calculate_next_run()
        task_schedule.save()
        print(f"Task {name} rescheduled with cron {cron}")


def sync_task_schedules():
    """
    Sync the Django Q schedules with CRON_SCHEDULES & get_command_schedules():
    - create missing schedules
    - update the func, cron, args & options of existing schedules
    - delete schedules of tasks & commands that were removed or renamed
    """
    for task_name, (task_cron, q_options) in CRON_SCHEDULES.items():
        sync_schedule(
            task_name, f"{TASK_FUNC_PREFIX}{task_name}", task_cron, kwargs=q_options
        )

    command_schedules = get_command_schedules()
    for schedule_name, (schedule_cron, command_args) in command_schedules.items():
        sync_schedule(schedule_name, COMMAND_FUNC, schedule_cron, args=command_args)

    for task_schedule in Schedule.objects.filter(
        func__startswith=TASK_FUNC_PREFIX
    ).exclude(name__in=CRON_SCHEDULES.keys()):
        task_schedule.delete()
        print(f"Task {task_schedule.name} unscheduled")

    for task_schedule in Schedule.objects.filter(func=COMMAND_FUNC).exclude(
        name__in=command_schedules.keys()
    ):
        task_schedule.delete()
        print(f"Task {task_schedule.name} unscheduled")


sync_task_schedules()
