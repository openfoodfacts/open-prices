import io
import shlex
from contextlib import redirect_stdout

from django import forms
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.core.management import CommandError, get_commands, load_command_class
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django_q.admin import ScheduleAdmin
from django_q.models import Schedule
from django_q.tasks import async_task

from open_prices.common.models import Cache
from open_prices.common.scheduled_commands import COMMAND_FUNC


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


@admin.register(Cache)
class CacheAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("cache_key", "expires")
    search_fields = ("cache_key",)
    fields = ("cache_key", "value", "expires")

    def has_delete_permission(self, request, obj=None):
        # delete an entry to force its refresh
        return True


# project commands that can't be launched from the admin
RUN_COMMAND_EXCLUDED = [
    "run_update_listener",  # daemon
    "import_public_data",  # dev only
    "generate_countries_json",  # dev only (writes a file in the repo)
    "import_product_db",  # a full resync takes longer than the task timeout (2h)
    "sync_scheduled_commands",  # deploy step (make sync-scheduled-commands)
]


def get_run_command_choices() -> list[tuple[str, str]]:
    return sorted(
        (name, name)
        for name, app_name in get_commands().items()
        if app_name.startswith("open_prices.") and name not in RUN_COMMAND_EXCLUDED
    )


class RunCommandForm(forms.Form):
    command = forms.ChoiceField(choices=get_run_command_choices)
    options = forms.CharField(
        required=False,
        help_text="e.g. --apply",
        widget=forms.TextInput(attrs={"size": 60}),
    )

    def clean(self):
        cleaned_data = super().clean()
        command_name = cleaned_data.get("command")
        if not command_name:
            return cleaned_data
        try:
            args = shlex.split(cleaned_data.get("options", ""))
        except ValueError as e:
            raise forms.ValidationError(f"Invalid options: {e}") from e
        # check the options with the command's own parser (before queuing it)
        command = load_command_class(get_commands()[command_name], command_name)
        try:
            # (--help & --version print to stdout)
            with redirect_stdout(io.StringIO()):
                command.create_parser("manage.py", command_name).parse_args(args)
        except CommandError as e:
            # the parser's message starts with its own "Error: " prefix
            error = str(e).removeprefix("Error: ")
            raise forms.ValidationError(f"Invalid options: {error}") from e
        except SystemExit as e:
            # --help & --version exit the parser
            raise forms.ValidationError(
                "Invalid options: --help and --version are not supported"
            ) from e
        cleaned_data["args"] = args
        return cleaned_data


# Django Q schedules are defined in the code (see common/scheduled_commands.py), and synced
# at each deploy: read-only in the admin (any change would be overwritten anyway)
admin.site.unregister(Schedule)


@admin.register(Schedule)
class ReadOnlyScheduleAdmin(ReadOnlyAdminMixin, ScheduleAdmin):
    change_list_template = "admin/django_q/schedule/change_list.html"

    def get_urls(self):
        return [
            path(
                "run-command/",
                self.admin_site.admin_view(self.run_command_view),
                name="django_q_schedule_run_command",
            ),
        ] + super().get_urls()

    def run_command_view(self, request):
        """
        Run a management command "once", with Django Q (async, logged in the
        Successful / Failed tasks, with the command output as result)
        """
        if not request.user.is_superuser:
            raise PermissionDenied
        form = RunCommandForm(request.POST or None)
        if request.method == "POST" and form.is_valid():
            command_name = form.cleaned_data["command"]
            task_id = async_task(
                COMMAND_FUNC,
                command_name,
                *form.cleaned_data["args"],
                # same group as the scheduled runs of the command
                group=command_name,
                # Django Q's Task.name max_length
                task_name=f"manual: {command_name} ({request.user})"[:100],
            )
            self.message_user(request, f"{command_name} queued (task {task_id})")
            return redirect(
                reverse("admin:django_q_success_changelist") + f"?q={command_name}"
            )
        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "app_label": self.model._meta.app_label,
            "title": "Run a command",
            "form": form,
        }
        return TemplateResponse(
            request, "admin/django_q/schedule/run_command.html", context
        )
