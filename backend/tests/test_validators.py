import pytest
from django.core.exceptions import ValidationError

from apps.common.validators import (
    only_from,
    validate_boosts,
    validate_condition,
    validate_scoring,
    validate_string_list,
)


def test_good_conditions_pass():
    validate_condition({})
    validate_condition({"all_flags": ["a"], "sensitive": False, "skin_types": ["dry"]})
    validate_condition({"any_of": [{"any_flags": ["a"]}, {"concern_bands": {"x": ["severe"]}}]})


@pytest.mark.parametrize(
    "bad",
    [
        "not an object",
        {"any_flag": ["a"]},  # misspelt key
        {"all_flags": "a"},  # should be a list
        {"all_flags": [1]},  # items must be text
        {"sensitive": "yes"},
        {"concern_bands": {"x": "severe"}},
        {"any_of": {"all_flags": ["a"]}},
        {"any_of": [{"bogus": 1}]},  # nested conditions are checked too
    ],
)
def test_bad_conditions_are_rejected(bad):
    with pytest.raises(ValidationError):
        validate_condition(bad)


def test_boosts():
    validate_boosts([{"condition": {"all_flags": ["a"]}, "boost": 2}])
    for bad in ([{"boost": 2}], [{"condition": {}, "boost": "2"}], {"condition": {}}):
        with pytest.raises(ValidationError):
            validate_boosts(bad)


def test_vocabulary_validator():
    check = only_from(["gel", "cream"])
    check(["gel"])
    with pytest.raises(ValidationError, match="Not allowed: oil"):
        check(["gel", "oil"])
    with pytest.raises(ValidationError):
        check("gel")


def test_string_list_and_scoring():
    validate_string_list(["a", "b"])
    with pytest.raises(ValidationError):
        validate_string_list(["a", 2])
    validate_scoring({"care_penalty": 2})
    with pytest.raises(ValidationError, match="Unknown scoring settings"):
        validate_scoring({"care_pentaly": 2})
