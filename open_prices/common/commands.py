import io
from contextlib import redirect_stdout

from django.core.management import call_command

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
    Run a management command with Django Q: scheduled (see common/tasks.py),
    or launched from the admin (see common/admin.py).

    A dedicated function (rather than Django's call_command) identifies the
    schedules managed by sync_task_schedules().

    Returns the command output (self.stdout, print() & the returned value),
    stored by Django Q as the task result.
    """
    output = io.StringIO()
    with redirect_stdout(output):
        call_command(*args, stdout=output, stderr=output)
    return truncate_output(output.getvalue())
