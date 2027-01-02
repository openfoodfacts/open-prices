from typing import Any

from open_prices.common import utils
from open_prices.locations import constants as location_constants


def validate_date_rules(instance: Any) -> dict[str, Any]:
    """
    - date format should be YYYY-MM-DD
    - date should not be in the future (we accept 1 day leniency for users in future time zones)  # noqa
    """
    errors: dict[str, Any] = dict()
    if instance.date:
        if type(instance.date) is str:
            utils.add_validation_error(
                errors,
                "date",
                "Parsing error. Expected format: YYYY-MM-DD",
            )
        elif utils.is_date_in_future(instance.date):
            utils.add_validation_error(
                errors,
                "date",
                "Should not be in the future",
            )
    return errors


def validate_location_rules(
    instance: Any,
    model_label: str,
    online_osm_error_message: str,
) -> dict[str, Any]:
    """
    - allow passing a location_id
    - location_osm_id should be set if location_osm_type is set
    - location_osm_type should be set if location_osm_id is set
    - some location fields should match the instance fields (on create)
    """
    errors: dict[str, Any] = dict()
    if instance.location_id:
        location = None
        from open_prices.locations.models import Location

        try:
            location = Location.objects.get(id=instance.location_id)
        except Location.DoesNotExist:
            utils.add_validation_error(
                errors,
                "location",
                "Location not found",
            )

        if location:
            if location.type == location_constants.TYPE_ONLINE:
                if instance.location_osm_id:
                    utils.add_validation_error(
                        errors,
                        "location_osm_id",
                        online_osm_error_message,
                    )
                if instance.location_osm_type:
                    utils.add_validation_error(
                        errors,
                        "location_osm_type",
                        online_osm_error_message,
                    )
            elif location.type == location_constants.TYPE_OSM:
                if not instance.id:  # skip these checks on update
                    for LOCATION_FIELD in instance.DUPLICATE_LOCATION_FIELDS:
                        location_field_value = getattr(
                            instance.location, LOCATION_FIELD.replace("location_", "")
                        )
                        if location_field_value:
                            instance_field_value = getattr(instance, LOCATION_FIELD)
                            if str(location_field_value) != str(instance_field_value):
                                utils.add_validation_error(
                                    errors,
                                    "location",
                                    f"Location {LOCATION_FIELD} ({location_field_value}) does not match the {model_label} {LOCATION_FIELD} ({instance_field_value})",
                                )
    else:
        if instance.location_osm_id:
            if not instance.location_osm_type:
                utils.add_validation_error(
                    errors,
                    "location_osm_type",
                    "Should be set if `location_osm_id` is filled",
                )
        if instance.location_osm_type:
            if not instance.location_osm_id:
                utils.add_validation_error(
                    errors,
                    "location_osm_id",
                    "Should be set if `location_osm_type` is filled",
                )
            elif instance.location_osm_id in [True, "true", "false", "none", "null"]:
                utils.add_validation_error(
                    errors,
                    "location_osm_id",
                    "Should not be a boolean or an invalid string",
                )
    return errors
