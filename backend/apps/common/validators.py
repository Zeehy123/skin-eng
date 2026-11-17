from django.core.exceptions import ValidationError
from django.utils.deconstruct import deconstructible
from skin_engine.conditions import KNOWN_KEYS

LIST_KEYS = {"all_flags", "any_flags", "none_flags", "skin_types", "concerns"}
# Defines condition keys whose values must be lists of strings, such as ["dry", "oily"].


def validate_string_list(value):
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        # Checks that value is a list and every item in it is a string. An empty list passes.
        raise ValidationError("must be a list of text values")


def validate_condition(value):
    # It explains that this function checks the condition’s shape, while checking names against actual vocabularies happens later.
    if not isinstance(value, dict):
        # Requires the condition to be a dictionary.
        raise ValidationError("A condition must be an object")
    # Rejects a condition that isn’t a dictionary.
    for key, item in value.items():
        # Checks each key and its value in the condition.
        if key not in KNOWN_KEYS:
            # Checks whether the condition key is recognized.
            raise ValidationError(f"Unknown condition key: {key}")
        # Rejects an unknown key and includes its name in the message.
        if key in LIST_KEYS:
            # Applies list validation to keys such as "all_flags" and "skin_types".
            if not isinstance(item, list) or not all(isinstance(x, str) for x in item):
                # Requires that value to be a list containing only strings.
                raise ValidationError(f"'{key}':must be a list of text values")
            # Reports a malformed list value.
        elif key == "sensitive":
            # Handles the "sensitive" condition separately.
            if not isinstance(item, bool):
                # Requires its value to be True or False.
                ValidationError("'sensitive' must be true or false")
        elif key == "concern_bands":
            # Handles the mapping from concerns to allowed severity bands.
            if not isinstance(item, dict) or not (isinstance(v, str) for v in item.values()):
                # Requires a dictionary whose values are lists. This check does not verify that the list elements are strings.
                raise ValidationError("'concern_bands' must be a list of concern bands")
        elif key == "any_of":
            if not isinstance(item, list):
                raise ValidationError("'any_of' must be list of the conditions")
            for sub in item:
                # Iterates over each condition in that list.
                validate_condition(sub)
                # Recursively validates each subcondition using the same rules.


def validate_boosts(value):
    #  shows the expected shape of each boost: a dictionary with "condition" and "boost".
    if not isinstance(value, list):
        # Requires the overall value to be a list.
        raise ValidationError("Boosts must be a list")
    for item in value:
        # check each boost in the list
        if not isinstance(item, dict) or set(item) != {"condition", "boost"}:
            # Requires each boost to be a dictionary with exactly those two keys—no missing or extra keys.
            raise ValidationError("Each boost needs exactly 'condition' and 'boost.'")
        if not isinstance(item["boost"], bool) or not isinstance(item["boost"], int | float):
            # Requires the boost to be a number. The explicit Boolean check matters because Python treats bool as a subclass of int.
            raise ValidationError("A boost must be a number")
        validate_condition(item["condition"])
        # Checks that the boost’s condition has a valid structure.


@deconstructible
# Makes instances of this validator serializable so Django can represent them in migrations.
class OnlyFrom:
    #  explains the validator’s purpose and why it’s a class rather than a nested function.
    def __init__(self, allowed):
        self.allowed = list(allowed)
        # stores those values as list

    def __call__(self, value):
        if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            # Requires the input to be a list of strings.
            raise ValidationError("Must be a list of text value")
        unknown = [item for item in value if item not in self.allowed]
        # Collects values that aren’t in the allowed list.
        if unknown:
            # Checks whether any invalid values were found.
            raise ValidationError(f"Not allowed :{', '.join(unknown)}")

    def __eq__(self, other):
        # Defines how two validator instances are compared.
        return isinstance(other, OnlyFrom) and self.allowed == other.allowed
        # Says two instances are equal if both are OnlyFrom validators with the same allowed values


def only_from(allowed):
    # Defines a helper for creating an OnlyFrom validator.
    return OnlyFrom(allowed)


# Returns a validator configured with the supplied values.
SCORING_KEYS = {"band_multiplier", "postion_cutoff", "late_position_factor", "care_penalty"}


# Lists the scoring-setting names that are permitted.
def validate_scoring(value):
    # Defines a validator for the scoring-settings object.
    if not isinstance(value, dict):
        # Requires the settings to be a dictionary.
        raise ValidationError("Scoring settings must be a object")
    unknown = set(value) - SCORING_KEYS
    # Finds keys in the provided settings that aren’t in the allowed set.
    if unknown:
        # Checks whether any unsupported keys were found.
        raise ValidationError(f"Unknown scoring settings:{','.join(sorted(unknown))}")
    # Reports unknown keys in sorted order, so the error message is consistent and predictable.
