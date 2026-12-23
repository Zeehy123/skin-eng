from skin_engine.conditions import Context, condition_ok, validate_condition


def ctx(**kw):
    return Context(**kw)


def test_empty_condition_always_passes():
    assert condition_ok({}, ctx())
    assert condition_ok(None, ctx())


def test_flag_keys():
    c = ctx(flags={"a", "b"})
    assert condition_ok({"all_flags": ["a", "b"]}, c)
    assert not condition_ok({"all_flags": ["a", "z"]}, c)
    assert condition_ok({"any_flags": ["z", "b"]}, c)
    assert not condition_ok({"any_flags": ["z"]}, c)
    assert condition_ok({"none_flags": ["z"]}, c)
    assert not condition_ok({"none_flags": ["a"]}, c)


def test_skin_type_needs_a_known_type():
    assert condition_ok({"skin_types": ["dry"]}, ctx(skin_type="dry"))
    assert not condition_ok({"skin_types": ["dry"]}, ctx(skin_type="oily"))
    assert not condition_ok({"skin_types": ["dry"]}, ctx(skin_type=None))


def test_sensitive_must_match_exactly():
    assert condition_ok({"sensitive": True}, ctx(sensitive=True))
    assert not condition_ok({"sensitive": True}, ctx(sensitive=False))
    assert condition_ok({"sensitive": False}, ctx(sensitive=False))


def test_concerns_and_bands():
    c = ctx(concerns=["dehydration"], bands={"dehydration": "severe"})
    assert condition_ok({"concerns": ["dehydration", "acne"]}, c)
    assert not condition_ok({"concerns": ["acne"]}, c)
    assert condition_ok({"concern_bands": {"dehydration": ["severe"]}}, c)
    assert not condition_ok({"concern_bands": {"dehydration": ["mild"]}}, c)


def test_any_of_gives_or_and_other_keys_still_apply():
    cond = {"any_of": [{"all_flags": ["a"]}, {"all_flags": ["b"]}], "skin_types": ["dry"]}
    assert condition_ok(cond, ctx(flags={"b"}, skin_type="dry"))
    assert not condition_ok(cond, ctx(flags={"c"}, skin_type="dry"))
    assert not condition_ok(cond, ctx(flags={"b"}, skin_type="oily"))


def test_validator_finds_typos(snapshot):
    problems = validate_condition(
        {"any_flags": ["over_exfoliaton"], "skin_types": ["drry"], "bogus": 1, "sensitive": "yes"},
        snapshot,
    )
    assert len(problems) == 4


def _all_seed_conditions(snapshot):
    for quiz in snapshot.quizzes.values():
        for question in quiz["questions"]:
            yield question["show_if"]
    for rule in snapshot.caution_rules:
        yield rule["condition"]
    for rule in snapshot.concern_ingredients:
        yield rule["condition"]
        for boost in rule.get("boosts", []):
            yield boost["condition"]
    for tip in snapshot.tips:
        yield tip["condition"]
    for template in snapshot.templates:
        yield template["condition"]


def test_every_condition_in_the_seed_is_valid(snapshot):
    for cond in _all_seed_conditions(snapshot):
        assert validate_condition(cond, snapshot) == [], cond
