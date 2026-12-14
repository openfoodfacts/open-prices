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
    schedules managed by sync_scheduled_commands().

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
