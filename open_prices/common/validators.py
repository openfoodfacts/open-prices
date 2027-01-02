from open_prices.common import utils


def validate_date_rules(instance):
    """
    - date format should be YYYY-MM-DD
    - date should not be in the future (we accept 1 day leniency for users in future time zones)  # noqa
    """
    errors = dict()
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
