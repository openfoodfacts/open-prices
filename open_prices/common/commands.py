from django.core.management import call_command


def run_scheduled_command(*args):
    """
    Run a management command scheduled with Django Q (see common/tasks.py).

    A dedicated function (rather than Django's call_command) identifies the
    schedules managed by sync_task_schedules(): schedules created in the admin
    with call_command are left untouched.
    """
    return call_command(*args)
