from open_prices.common import utils
from open_prices.proofs import constants as proof_constants


def validate_proof_type_price_tag_rules(instance):
    errors = dict()
    if not instance.type == proof_constants.TYPE_PRICE_TAG:
        if instance.ready_for_price_tag_validation:
            utils.add_validation_error(
                errors,
                "ready_for_price_tag_validation",
                f"Can only be set if type is {proof_constants.TYPE_PRICE_TAG}",
            )
    # the price tag validation relies on the price tag extraction (LLM)
    if (
        instance.ready_for_price_tag_validation
        and not instance.ready_for_llm_processing
    ):
        utils.add_validation_error(
            errors,
            "ready_for_price_tag_validation",
            "Can only be set if ready_for_llm_processing is True",
        )
    return errors


def validate_proof_type_receipt_rules(instance):
    errors = dict()
    if not instance.type == proof_constants.TYPE_RECEIPT:
        if instance.receipt_price_count is not None:
            utils.add_validation_error(
                errors,
                "receipt_price_count",
                f"Can only be set if type is {proof_constants.TYPE_RECEIPT}",
            )
        if instance.receipt_price_total is not None:
            utils.add_validation_error(
                errors,
                "receipt_price_total",
                f"Can only be set if type is {proof_constants.TYPE_RECEIPT}",
            )
        if instance.receipt_online_delivery_costs is not None:
            utils.add_validation_error(
                errors,
                "receipt_online_delivery_costs",
                f"Can only be set if type is {proof_constants.TYPE_RECEIPT}",
            )
    return errors


def validate_proof_type_consumption_rules(instance):
    errors = dict()
    if instance.type not in proof_constants.TYPE_GROUP_CONSUMPTION_LIST:
        if instance.owner_consumption is not None:
            utils.add_validation_error(
                errors,
                "owner_consumption",
                f"Can only be set if type is consumption ({proof_constants.TYPE_GROUP_CONSUMPTION_LIST})",
            )
    return errors


def validate_price_tag_bounding_box_rules(instance):
    errors = dict()
    if instance.bounding_box is not None:
        if len(instance.bounding_box) != 4:
            utils.add_validation_error(
                errors,
                "bounding_box",
                "Should have 4 values.",
            )
        else:
            if not all(isinstance(value, float) for value in instance.bounding_box):
                utils.add_validation_error(
                    errors,
                    "bounding_box",
                    "Values should be floats.",
                )
            elif not all(value >= 0 and value <= 1 for value in instance.bounding_box):
                utils.add_validation_error(
                    errors,
                    "bounding_box",
                    "Values should be between 0 and 1.",
                )
            else:
                y_min, x_min, y_max, x_max = instance.bounding_box
                if y_min >= y_max or x_min >= x_max:
                    utils.add_validation_error(
                        errors,
                        "bounding_box",
                        "Values should be in the format [y_min, x_min, y_max, x_max].",
                    )
    return errors


def validate_price_tag_relationship_rules(instance):
    """
    instance.proof and instance.price are fetched with select_related
    in the view (when the action is "create" or "update").
    We therefore only check the validity of the relationship if the user
    tries to update the price tag.
    """
    errors = dict()
    if instance.proof:
        if instance.proof.type != proof_constants.TYPE_PRICE_TAG:
            utils.add_validation_error(
                errors,
                "proof",
                "Should have type PRICE_TAG.",
            )

    if instance.proof_prediction:
        if instance.proof_prediction.proof_id != instance.proof.id:
            utils.add_validation_error(
                errors,
                "proof_prediction",
                "Should belong to the same proof.",
            )

    if instance.price:
        if instance.proof and instance.price.proof_id != instance.proof.id:
            utils.add_validation_error(
                errors,
                "price",
                "Should belong to the same proof.",
            )
        if instance.status is None:
            instance.status = proof_constants.PriceTagStatus.linked_to_price.value
        elif instance.status != proof_constants.PriceTagStatus.linked_to_price.value:
            utils.add_validation_error(
                errors,
                "status",
                "Should be `linked_to_price` when price_id is set.",
            )
    return errors


def validate_receipt_item_relationship_rules(instance):
    """
    Same rules as validate_price_tag_relationship_rules:
    - the proof should have type RECEIPT
    - the proof_prediction & the price should belong to the same proof
    - the status should be `linked_to_price` when price_id is set
    """
    errors = dict()
    if instance.proof_id:
        if instance.proof.type != proof_constants.TYPE_RECEIPT:
            utils.add_validation_error(
                errors,
                "proof",
                "Should have type RECEIPT.",
            )

    if instance.proof_prediction:
        if instance.proof_prediction.proof_id != instance.proof_id:
            utils.add_validation_error(
                errors,
                "proof_prediction",
                "Should belong to the same proof.",
            )

    if instance.price:
        if instance.proof_id and instance.price.proof_id != instance.proof_id:
            utils.add_validation_error(
                errors,
                "price",
                "Should belong to the same proof.",
            )
        if instance.status is None:
            instance.status = proof_constants.ReceiptItemStatus.linked_to_price.value
        elif instance.status != proof_constants.ReceiptItemStatus.linked_to_price.value:
            utils.add_validation_error(
                errors,
                "status",
                "Should be `linked_to_price` when price_id is set.",
            )
    return errors
