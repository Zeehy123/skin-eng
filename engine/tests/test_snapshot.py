import pytest

from skin_engine.snapshot import Snapshot


def test_loads_the_seed(snapshot):
    assert len(snapshot.products) == 14
    assert set(snapshot.concerns) == {"hyperpigmentation", "dehydration"}
    assert snapshot.skin_types == ["normal", "dry", "oily", "combination"]


def test_option_lookup_points_back_to_its_question(snapshot):
    question, option = snapshot.options["dh6a"]
    assert question["code"] == "dh6"
    assert option["text"] == "Yes"


def test_newest_published_quiz_is_found(snapshot):
    assert snapshot.quiz_by_kind("skin_type")["code"] == "skin_type_v1"
    assert snapshot.concern_quiz("dehydration")["code"] == "dehydration_v1"
    assert snapshot.concern_quiz("acne") is None


def test_duplicate_codes_are_rejected(snapshot):
    broken = {**snapshot.data, "quizzes": snapshot.data["quizzes"] + snapshot.data["quizzes"]}
    with pytest.raises(ValueError, match="Duplicate code"):
        Snapshot(broken)


def test_ingredient_names_are_short_and_lower_case(snapshot):
    assert snapshot.ingredient_name("panthenol") == "panthenol"
    assert snapshot.ingredient_name("hyaluronic_acid") == "hyaluronic acid"
    assert snapshot.ingredient_name("ascorbic_acid_l") == "l-ascorbic acid"
