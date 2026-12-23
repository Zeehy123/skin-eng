import json

import pytest

from skin_engine.flow import next_question
from skin_engine.tally import AnswerError


def walk(snapshot, concerns, declared=None, answers=None):
    """Answer every question with its first real option. Returns (answers, asked codes)."""
    answers = dict(answers or {})
    asked = []
    for _ in range(100):
        step = next_question(snapshot, answers, concerns, declared)
        if step["status"] == "done":
            return answers, asked
        question = step["question"]
        asked.append(question["code"])
        real = [o for o in question["options"] if not o["not_sure"]]
        answers[question["code"]] = [real[0]["code"]]
    raise AssertionError("the quiz never finished")


def test_first_question_is_the_optional_sensitive_profile_question(snapshot):
    step = next_question(snapshot, {}, [])
    assert step["status"] == "question"
    question = step["question"]
    assert (question["code"], question["optional"], question["sensitive"]) == ("pf1", True, True)
    assert question["purpose"]


def test_skipping_an_optional_question_moves_on(snapshot):
    step = next_question(snapshot, {"pf1": []}, [])
    assert step["question"]["code"] == "st1"


def test_scores_and_effects_are_never_exposed(snapshot):
    step = next_question(snapshot, {"pf1": []}, [])
    assert "effects" not in json.dumps(step)
    assert set(step["question"]["options"][0]) == {"code", "text", "not_sure"}


def test_declared_skin_type_skips_the_skin_quiz(snapshot):
    _, asked = walk(snapshot, [], declared="dry")
    assert asked == ["pf1"]


def test_skin_quiz_asks_every_question_once(snapshot):
    _, asked = walk(snapshot, [])
    assert asked == ["pf1", "st1", "st2", "st3", "st4", "st5", "st6"]


def test_concern_questions_come_after_the_basics(snapshot):
    answers, asked = walk(snapshot, ["hyperpigmentation"], declared="dry")
    assert asked == ["pf1", "hp1", "hp2", "hp3", "hp4", "hp5", "hp6"]
    assert next_question(snapshot, answers, ["hyperpigmentation"], "dry")["status"] == "done"


def test_conditional_question_depends_on_skin_type(snapshot):
    _, dry = walk(snapshot, ["dehydration"], declared="dry")
    _, oily = walk(snapshot, ["dehydration"], declared="oily")
    assert "dh6" not in dry
    assert "dh6" in oily


def test_seed_cases_are_complete(snapshot, cases):
    for letter in "ABE":
        case = cases[letter]
        assert next_question(snapshot, case["answers"], case["concerns"])["status"] == "done"
    partial = {k: v for k, v in cases["A"]["answers"].items() if k != "dh10"}
    step = next_question(snapshot, partial, cases["A"]["concerns"])
    assert step["question"]["code"] == "dh10"


def test_progress_counts_answered_questions(snapshot):
    step = next_question(snapshot, {"pf1": [], "st1": ["st1a"]}, [])
    assert step["progress"] == {"answered": 2, "total": 7}


def test_bad_input_is_rejected(snapshot):
    with pytest.raises(AnswerError):
        next_question(snapshot, {}, ["acne"])
    with pytest.raises(AnswerError):
        next_question(snapshot, {"st1": ["st2a"]}, [])
