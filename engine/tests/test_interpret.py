from skin_engine.interpret import concern_bands, interpret_skin
from skin_engine.tally import Tally, tally_answers


def skin(snapshot, answers, **kw):
    tally = tally_answers(snapshot, answers, ["skin_type_v1"])
    return interpret_skin(snapshot, tally, **kw)


def test_clear_combination_skin(snapshot):
    answers = {"st1": "st1d", "st2": "st2d", "st3": "st3c", "st4": "st4b"}
    profile = skin(snapshot, answers)
    assert profile.skin_type == "combination"
    assert (profile.confidence, profile.runner_up) == ("high", None)
    assert profile.sensitive is False


def test_dry_and_sensitive(snapshot):
    answers = {"st1": "st1a", "st2": "st2a", "st3": "st3a", "st5": "st5c", "st6": "st6b"}
    profile = skin(snapshot, answers)
    assert profile.skin_type == "dry"
    assert profile.sensitive is True


def test_sensitivity_threshold(snapshot):
    base = {"st1": "st1a", "st2": "st2a", "st3": "st3a"}
    assert skin(snapshot, {**base, "st5": "st5b", "st6": "st6b"}).sensitive is False  # 1 + 1 = 2
    assert skin(snapshot, {**base, "st5": "st5b", "st6": "st6c"}).sensitive is True  # 1 + 2 = 3


def test_too_few_real_answers(snapshot):
    answers = {"st1": "st1e", "st2": "st2e", "st3": "st3e", "st4": "st4d"}
    assert skin(snapshot, answers).outcome == "needs_more_answers"
    assert skin(snapshot, {"st1": "st1a", "st2": "st2a"}).outcome == "needs_more_answers"


def test_oily_and_dry_together_means_combination(snapshot):
    profile = skin(snapshot, {"st1": "st1a", "st2": "st2a", "st3": "st3d"})
    assert profile.skin_type == "combination"
    assert profile.confidence == "medium"
    assert profile.runner_up == "dry"


def test_close_call_shows_a_runner_up(snapshot):
    profile = skin(snapshot, {"st1": "st1a", "st2": "st2b", "st4": "st4a"})  # dry 4, normal 3
    assert (profile.skin_type, profile.runner_up, profile.confidence) == ("dry", "normal", "low")


def test_declared_skin_type_skips_the_quiz(snapshot):
    profile = skin(snapshot, {}, declared="oily", declared_sensitive=True)
    assert (profile.skin_type, profile.confidence, profile.sensitive) == ("oily", "declared", True)


def test_concern_bands(snapshot):
    def bands(concern, total):
        return concern_bands(snapshot, Tally(severity={concern: total}), [concern])[concern]

    assert [bands("dehydration", n) for n in (0, 2, 3, 5, 6, 11)] == [
        "mild",
        "mild",
        "moderate",
        "moderate",
        "severe",
        "severe",
    ]
    assert [bands("hyperpigmentation", n) for n in (1, 2, 3)] == ["mild", "moderate", "severe"]
