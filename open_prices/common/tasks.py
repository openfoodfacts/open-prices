from django.conf import settings
from django.db.models import Q
from django_q.models import Schedule
from django_q.tasks import schedule

# the former scheduled tasks (functions of this module), replaced by commands (#1705):
# their schedules are deleted by sync_task_schedules()
TASK_FUNC_PREFIX = "open_prices.common.tasks."


def get_command_schedules() -> dict[str, tuple[str, list[str]]]:
    """
    Management commands, scheduled with Django Q (run in the qcluster worker)
    {schedule_name: (cron, [command_name, *command_options])}
    """
    command_schedules = {
        # daily
        "create_flags_from_price_outliers": (
            "30 0 * * *",
            ["create_flags_from_price_outliers"],
        ),
        "fix_proof_fields": ("0 1 * * *", ["fix_proof_fields"]),
        "cleanup_product_barcodes": ("10 1 * * *", ["cleanup_product_barcodes"]),
        # django-simple-history: a historical record is created on every save,
        # even if no field changed: delete these duplicates (of the last 2 days)
        "clean_duplicate_history": (
            "20 1 * * *",
            [
                "clean_duplicate_history",
                "--auto",
                f"--minutes={2 * 24 * 60}",
                "--verbosity=0",
            ],
        ),
        "update_challenges": ("30 1 * * *", ["update_challenges"]),
        "update_user_counts": ("0 2 * * *", ["update_user_counts"]),
        "update_badges": ("5 2 * * *", ["update_badges"]),
        "update_total_stats": ("10 2 * * *", ["update_total_stats"]),
        "export_public_data": ("0 23 * * *", ["export_public_data"]),
        # every start of the week
        "update_price_category_tags": ("15 2 * * 1", ["update_price_category_tags"]),
        "update_location_counts": ("20 2 * * 1", ["update_location_counts"]),
        "update_product_counts": ("30 2 * * 1", ["update_product_counts"]),
        # every 5 minutes
        "cleanup_draft_proofs": ("*/5 * * * *", ["cleanup_draft_proofs"]),
    }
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


def sync_schedule(name: str, cron: str, command_args: list[str]) -> None:
    """
    Create the Django Q (cron) schedule of a command,
    or update its func, cron & args
    """
    args = tuple(command_args)
    command_schedule = Schedule.objects.filter(name=name).first()
    if not command_schedule:
        schedule(
            COMMAND_FUNC,
            *args,
            name=name,
            schedule_type=Schedule.CRON,
            cron=cron,
            # wait for the next cron run (instead of running it right away)
            next_run=Schedule(
                schedule_type=Schedule.CRON, cron=cron
            ).calculate_next_run(),
        )
        print(f"Task {name} scheduled with cron {cron}")
    elif (
        command_schedule.func != COMMAND_FUNC
        or command_schedule.schedule_type != Schedule.CRON
        or command_schedule.cron != cron
        or command_schedule.args != str(args)
        or command_schedule.kwargs not in (None, "", str({}))
    ):
        command_schedule.func = COMMAND_FUNC
        command_schedule.schedule_type = Schedule.CRON
        command_schedule.cron = cron
        command_schedule.args = str(args)
        command_schedule.kwargs = str({})
        command_schedule.next_run = command_schedule.calculate_next_run()
        command_schedule.save()
        print(f"Task {name} rescheduled with cron {cron}")


def sync_task_schedules():
    """
    Sync the Django Q schedules with get_command_schedules():
    - create missing schedules
    - update the func, cron & args of existing schedules
    - delete the schedules of the commands that were removed or renamed
      (and of the former tasks)
    Run at each deploy, with the sync_task_schedules command
    (make sync-task-schedules)
    """
    command_schedules = get_command_schedules()
    for schedule_name, (schedule_cron, command_args) in command_schedules.items():
        sync_schedule(schedule_name, schedule_cron, command_args)

    for task_schedule in Schedule.objects.filter(
        Q(func=COMMAND_FUNC) | Q(func__startswith=TASK_FUNC_PREFIX)
    ).exclude(func=COMMAND_FUNC, name__in=command_schedules.keys()):
        task_schedule.delete()
        print(f"Task {task_schedule.name} unscheduled")
