from itertools import pairwise

from django.db import models, transaction
from rest_framework import serializers
from simple_history.utils import bulk_update_with_history

HISTORY_FIELDS = [
    "history_id",
    "history_date",
    "history_change_reason",
    "history_type",
    "history_user_id",
]

HISTORY_TYPE_CHOICES = [("+", "Created"), ("~", "Changed"), ("-", "Deleted")]


def get_history_user_from_request(request, **kwargs):
    """
    Custom function to get the history user from the request.
    This function is used to override the default behavior
    to store a string instead of a User instance.
    https://github.com/django-commons/django-simple-history/blob/master/simple_history/models.py
    """
    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        return user.user_id
    return None


def history_user_getter(instance):
    """
    Override the default history user getter to use 'history_user_id' field.
    https://django-simple-history.readthedocs.io/en/stable/user_tracking.html#manually-track-user-model
    """
    return instance.history_user_id


def history_user_setter(instance, user_id):
    """
    Override the default history user setter to use 'history_user_id' field.
    https://django-simple-history.readthedocs.io/en/stable/user_tracking.html#manually-track-user-model
    """
    instance.history_user_id = user_id


def build_instance_history_list(instance):
    history_list = []
    instance_history = instance.history.all()  # ordered by -history_date

    # iterate over pairs of consecutive history records
    for new_record, old_record in pairwise(instance_history.iterator()):
        delta = new_record.diff_against(old_record)
        if delta.changes:
            history_entry = {
                field: getattr(new_record, field) for field in HISTORY_FIELDS
            }
            history_entry["changes"] = [
                {
                    "field": change.field,
                    "old": change.old,
                    "new": change.new,
                }
                for change in delta.changes
            ]
            history_list.append(history_entry)

    # append the initial creation entry
    history_entry = {
        field: getattr(instance_history.last(), field) for field in HISTORY_FIELDS
    }
    history_entry["changes"] = []
    history_list.append(history_entry)

    return history_list


class HistorySerializer(serializers.Serializer):
    history_id = serializers.IntegerField()
    history_date = serializers.DateTimeField()
    history_change_reason = serializers.CharField()
    history_type = serializers.ChoiceField(choices=HISTORY_TYPE_CHOICES)
    history_user_id = serializers.CharField()
    changes = serializers.ListField()


def get_id_list_without_tags(queryset: models.QuerySet, tag_list: list[str]) -> list:
    """Ids of the queryset objects that miss at least one of the tags"""
    return list(queryset.exclude(tags__contains=tag_list).values_list("id", flat=True))


def add_tags_with_history(
    queryset: models.QuerySet,
    tag_list: list[str],
    change_reason: str,
    batch_size: int = 500,
):
    """
    Add the tags to the queryset objects that miss them, with a history entry
    (bulk update: no save() (validation) & no post_save signal)
    - the model needs a `tags` ArrayField & a simple_history `history`
    - in batches: each batch is re-read through the queryset (the objects
    might not match anymore, or might have the tags already) & locked
    - the full objects are loaded (the history entry copies all their fields)
    """
    model = queryset.model
    id_list = get_id_list_without_tags(queryset, tag_list)
    for i in range(0, len(id_list), batch_size):
        with transaction.atomic():
            # the queryset might have a DISTINCT (not allowed with FOR UPDATE)
            obj_list = list(
                model.objects.select_for_update().filter(
                    id__in=queryset.exclude(tags__contains=tag_list)
                    .filter(id__in=id_list[i : i + batch_size])
                    .values("id")
                )
            )
            # check again on the locked objects: the subquery might have run
            # before another transaction (holding the lock) added the tags
            obj_list_changed = []
            for obj in obj_list:
                new_tag_list = [tag for tag in tag_list if tag not in obj.tags]
                if new_tag_list:
                    obj.tags.extend(new_tag_list)
                    obj_list_changed.append(obj)
            bulk_update_with_history(
                obj_list_changed,
                model,
                ["tags"],
                default_change_reason=change_reason,
            )
