import pytest

from skin_engine.conditions import Context
from skin_engine.tally import AnswerError, Tally, tally_answers


def test_effects_add_up(snapshot):
    answers = {"st1": ["st1a"], "st2": ["st2a"], "st4": ["st4a"], "st5": ["st5c"]}
    tally = tally_answers(snapshot, answers, ["skin_type_v1"])
    assert tally.scores == {"dry": 6, "normal": 1, "sensitive": 3}


def test_every_effect_kind_is_applied(snapshot):
    answers = {"dh1": "dh1d", "hp4": "hp4c", "hp6": "hp6b"}
    tally = tally_answers(snapshot, answers, ["dehydration_v1", "hyperpigmentation_v1"])
    assert tally.severity == {"dehydration": 2}
    assert tally.flags == {"possible_barrier_damage"}
    assert tally.cautions == {"all_actives"}
    assert tally.required_steps == {"sunscreen": 3}
    assert len(tally.red_flags) == 1


def test_not_sure_does_not_count_as_a_real_answer(snapshot):
    answers = {"st1": ["st1e"], "st2": ["st2a"]}
    tally = tally_answers(snapshot, answers, ["skin_type_v1"])
    assert tally.real_answers == {"skin_type_v1": 1}


def test_bad_answers_are_rejected(snapshot):
    quizzes = ["skin_type_v1", "dehydration_v1"]
    with pytest.raises(AnswerError, match="Unknown question"):
        tally_answers(snapshot, {"zz9": ["a"]}, quizzes)
    with pytest.raises(AnswerError, match="does not belong"):
        tally_answers(snapshot, {"st1": ["st2a"]}, quizzes)
    with pytest.raises(AnswerError, match="only one answer"):
        tally_answers(snapshot, {"st1": ["st1a", "st1b"]}, quizzes)
    with pytest.raises(AnswerError, match="Not sure"):
        tally_answers(snapshot, {"dh2": ["dh2b", "dh2e"]}, quizzes)


def test_multiple_choice_adds_every_chosen_option(snapshot):
    tally = tally_answers(snapshot, {"dh2": ["dh2b", "dh2c", "dh2b"]}, ["dehydration_v1"])
    assert tally.flags == {"over_exfoliation", "dry_air"}


def test_hidden_questions_are_ignored(snapshot):
    answers = {"dh6": ["dh6a"]}  # shown only to oily or combination skin
    dry = Context(skin_type="dry")
    oily = Context(skin_type="oily")
    assert tally_answers(snapshot, answers, ["dehydration_v1"], dry).flags == set()
    assert tally_answers(snapshot, answers, ["dehydration_v1"], oily).flags == {"oily_dehydrated"}


def test_merge_combines_two_tallies():
    a = Tally(scores={"dry": 2}, flags={"x"}, required_steps={"sunscreen": 1})
    b = Tally(scores={"dry": 3}, flags={"y"}, required_steps={"sunscreen": 3}, red_flags=["r"])
    merged = a.merged(b)
    assert merged.scores == {"dry": 5}
    assert merged.flags == {"x", "y"}
    assert merged.required_steps == {"sunscreen": 3}
    assert merged.red_flags == ["r"]
