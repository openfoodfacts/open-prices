from open_prices.common import utils
from open_prices.locations import constants as location_constants


def validate_location_type_osm_rules(instance):
    errors = dict()
    if instance.type == location_constants.TYPE_OSM:
        for field_name in instance.TYPE_OSM_MANDATORY_FIELDS:
            if not getattr(instance, field_name):
                utils.add_validation_error(
                    errors, field_name, f"Should be set (type is {instance.type})"
                )
        if instance.osm_id in [True, "true", "false", "none", "null"]:
            utils.add_validation_error(
                errors, "osm_id", "Should not be a boolean or an invalid string"
            )
        for field_name in instance.TYPE_ONLINE_MANDATORY_FIELDS:
            if getattr(instance, field_name):
                utils.add_validation_error(
                    errors, field_name, f"Should not be set (type is {instance.type})"
                )
    return errors


def validate_location_type_online_rules(instance):
    errors = dict()
    if instance.type == location_constants.TYPE_ONLINE:
        for field_name in instance.TYPE_ONLINE_MANDATORY_FIELDS:
            if not getattr(instance, field_name):
                utils.add_validation_error(
                    errors, field_name, f"Should be set (type is {instance.type})"
                )
        for field_name in instance.TYPE_OSM_MANDATORY_FIELDS:
            if getattr(instance, field_name):
                utils.add_validation_error(
                    errors, field_name, f"Should not be set (type is {instance.type})"
                )
    return errors


def validate_location_reference_rules(instance, model_label, online_osm_error_message):
    """
    - allow passing a location_id
    - location_osm_id should be set if location_osm_type is set
    - location_osm_type should be set if location_osm_id is set
    - some location fields should match the instance fields (on create)
    """
    errors = dict()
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
