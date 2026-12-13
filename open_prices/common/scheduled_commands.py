import io
from contextlib import redirect_stdout

from django.conf import settings
from django.core.management import call_command
from django_q.models import Schedule


def get_scheduled_commands() -> dict[str, tuple[str, list[str]]]:
    """
    Management commands, scheduled with Django Q (run in the qcluster worker)
    {schedule_name: (cron, [command_name, *command_options])}
    """
    scheduled_commands = {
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
        # remove the duplicates first: they block the price-only matches
        "remove_duplicate_prices": (
            "40 2 * * 1",
            ["remove_duplicate_prices", "--apply", "--verbosity=0"],
        ),
        # only the proofs with recent activity (8 days: 1 day of overlap)
        "match_price_tags_with_existing_prices": (
            "45 2 * * 1",
            ["match_price_tags_with_existing_prices", "--days=8", "--verbosity=0"],
        ),
        "match_receipt_items_with_existing_prices": (
            "0 3 * * 1",
            ["match_receipt_items_with_existing_prices", "--days=8", "--verbosity=0"],
        ),
        # every 5 minutes
        "cleanup_draft_proofs": ("*/5 * * * *", ["cleanup_draft_proofs"]),
    }
    # daily imports of the OxF dumps: disabled in production (the products are
    # kept in sync with the Redis stream, see run_update_listener)
    if settings.ENABLE_IMPORT_OBF_DB_TASK:
        scheduled_commands["import_product_db_obf"] = (
            "0 15 * * *",
            ["import_product_db", "--flavor=obf"],
        )
    if settings.ENABLE_IMPORT_OPFF_DB_TASK:
        scheduled_commands["import_product_db_opff"] = (
            "10 15 * * *",
            ["import_product_db", "--flavor=opff"],
        )
    if settings.ENABLE_IMPORT_OPF_DB_TASK:
        scheduled_commands["import_product_db_opf"] = (
            "20 15 * * *",
            ["import_product_db", "--flavor=opf"],
        )
    if settings.ENABLE_IMPORT_OFF_DB_TASK:
        scheduled_commands["import_product_db_off"] = (
            "30 15 * * *",
            ["import_product_db", "--flavor=off"],
        )
        # after the OFF import (~1h, the task timeout is 2h)
        scheduled_commands["import_product_db_off_obsolete"] = (
            "30 17 * * *",
            ["import_product_db", "--flavor=off", "--obsolete"],
        )
    return scheduled_commands


OUTPUT_MAX_LENGTH = 10000
OUTPUT_TRUNCATION_MARKER = "\n[...]\n"


def truncate_output(output: str) -> str:
    """Keep the start & the end (summary, error) of a long output"""
    if len(output) <= OUTPUT_MAX_LENGTH:
        return output
    half = OUTPUT_MAX_LENGTH // 2
    return output[:half] + OUTPUT_TRUNCATION_MARKER + output[-half:]


def run_scheduled_command(*args) -> str:
    """
    Run a management command with Django Q: scheduled (see get_scheduled_commands),
    or launched from the admin (see common/admin.py).

    Returns the command output (self.stdout, print() & the returned value),
    stored by Django Q as the task result.
    """
    output = io.StringIO()
    try:
        with redirect_stdout(output):
            call_command(*args, stdout=output, stderr=output)
    except Exception as e:
        # keep the output in the failed task's result (the traceback)
        e.add_note(f"Command output:\n{truncate_output(output.getvalue())}")
        raise
    return truncate_output(output.getvalue())


# the Django Q func of the scheduled commands
# (not "django.core.management.call_command": see run_scheduled_command)
COMMAND_FUNC = "open_prices.common.scheduled_commands.run_scheduled_command"


def sync_scheduled_commands():
    """
    Sync the Django Q schedules with get_scheduled_commands() (at each deploy,
    make sync-scheduled-commands): unchanged schedules are left as is (next run)
    """
    scheduled_commands = get_scheduled_commands()
    for name, (cron, command_args) in scheduled_commands.items():
        fields = {
            "func": COMMAND_FUNC,
            "args": str(tuple(command_args)),
            "kwargs": None,
            "schedule_type": Schedule.CRON,
            "cron": cron,
        }
        if not Schedule.objects.filter(name=name, **fields).exists():
            Schedule.objects.update_or_create(
                name=name,
                defaults={
                    **fields,
                    # wait for the next cron run (instead of running it right away)
                    "next_run": Schedule(**fields).calculate_next_run(),
                },
            )
            print(f"Scheduled command {name} synced with cron {cron}")
    # the admin is read-only: the other schedules are obsolete (e.g. the former tasks)
    obsolete_schedules = Schedule.objects.exclude(name__in=scheduled_commands)
    for name in obsolete_schedules.values_list("name", flat=True):
        print(f"Scheduled command {name} deleted")
    obsolete_schedules.delete()
