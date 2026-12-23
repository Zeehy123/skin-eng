"""Small checks shared by several apps."""

from django.core.exceptions import ValidationError
from django.utils.deconstruct import deconstructible

from skin_engine.conditions import KNOWN_KEYS

LIST_KEYS = {"all_flags", "any_flags", "none_flags", "skin_types", "concerns"}


def validate_string_list(value):
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValidationError("Must be a list of text values.")


def validate_condition(value):
    """Check the shape of a condition.

    Names (flags, skin types, concerns) are checked against the real vocabularies
    later, when a quiz is published. Here we only make sure the structure is sound.
    """
    if not isinstance(value, dict):
        raise ValidationError("A condition must be an object.")
    for key, item in value.items():
        if key not in KNOWN_KEYS:
            raise ValidationError(f"Unknown condition key: {key}")
        if key in LIST_KEYS:
            if not isinstance(item, list) or not all(isinstance(x, str) for x in item):
                raise ValidationError(f"'{key}' must be a list of text values.")
        elif key == "sensitive":
            if not isinstance(item, bool):
                raise ValidationError("'sensitive' must be true or false.")
        elif key == "concern_bands":
            if not isinstance(item, dict) or not all(isinstance(v, list) for v in item.values()):
                raise ValidationError("'concern_bands' must map each concern to a list of bands.")
        elif key == "any_of":
            if not isinstance(item, list):
                raise ValidationError("'any_of' must be a list of conditions.")
            for sub in item:
                validate_condition(sub)


def validate_boosts(value):
    """Each boost is {'condition': {...}, 'boost': number}."""
    if not isinstance(value, list):
        raise ValidationError("Boosts must be a list.")
    for item in value:
        if not isinstance(item, dict) or set(item) != {"condition", "boost"}:
            raise ValidationError("Each boost needs exactly 'condition' and 'boost'.")
        if isinstance(item["boost"], bool) or not isinstance(item["boost"], int | float):
            raise ValidationError("A boost must be a number.")
        validate_condition(item["condition"])


@deconstructible
class OnlyFrom:
    """Accepts a list of text values that all come from a fixed vocabulary.

    It is a class (not a nested function) so Django can write it into migrations.
    """

    def __init__(self, allowed):
        self.allowed = list(allowed)

    def __call__(self, value):
        if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            raise ValidationError("Must be a list of text values.")
        unknown = [item for item in value if item not in self.allowed]
        if unknown:
            raise ValidationError(f"Not allowed: {', '.join(unknown)}")

    def __eq__(self, other):
        return isinstance(other, OnlyFrom) and self.allowed == other.allowed


def only_from(allowed):
    return OnlyFrom(allowed)


SCORING_KEYS = {"band_multiplier", "position_cutoff", "late_position_factor", "care_penalty"}


def validate_scoring(value):
    if not isinstance(value, dict):
        raise ValidationError("Scoring settings must be an object.")
    unknown = set(value) - SCORING_KEYS
    if unknown:
        raise ValidationError(f"Unknown scoring settings: {', '.join(sorted(unknown))}")
