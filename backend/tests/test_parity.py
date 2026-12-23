"""The database must give the engine exactly what the seed file gives it."""

import pytest

from apps.brands.models import Brand
from apps.recommender.snapshot import build_snapshot, build_snapshot_data
from skin_engine.engine import recommend
from skin_engine.flow import next_question
from skin_engine.snapshot import Snapshot

pytestmark = pytest.mark.django_db


@pytest.fixture
def db_data(seeded):
    return build_snapshot_data(Brand.objects.get(slug="demo-skin-co"))


def by_code(items):
    return {item["code"]: item for item in items}


def test_sections_where_order_matters_match_exactly(db_data, seed):
    for key in ("caution_rules", "concern_ingredients", "advice_tips", "routine_templates"):
        assert db_data[key] == seed[key], key
    assert db_data["vocabularies"]["skin_types"] == seed["vocabularies"]["skin_types"]
    assert db_data["scoring"] == seed["scoring"]
    assert db_data["brand"] == seed["brand"]


def test_quizzes_match_exactly(db_data, seed):
    assert db_data["quizzes"] == seed["quizzes"]


def test_lookup_sections_match_by_code(db_data, seed):
    assert by_code(db_data["ingredients"]) == by_code(seed["ingredients"])
    assert by_code(db_data["vocabularies"]["flags"]) == by_code(seed["vocabularies"]["flags"])
    assert by_code(db_data["vocabularies"]["step_types"]) == by_code(
        seed["vocabularies"]["step_types"]
    )

    def groups(items):
        return {g["code"]: {**g, "ingredients": sorted(g["ingredients"])} for g in items}

    assert groups(db_data["caution_groups"]) == groups(seed["caution_groups"])

    def concerns(items):
        return {c["code"]: {**c, "sources": sorted(c["sources"])} for c in items}

    assert concerns(db_data["concerns"]) == concerns(seed["concerns"])

    def products(items):
        return {p["code"]: {**p, "skin_types": sorted(p["skin_types"])} for p in items}

    assert products(db_data["products"]) == products(seed["products"])


@pytest.mark.parametrize("letter", ["A", "B", "C", "D", "E"])
def test_the_engine_gives_identical_results(seeded, seed, letter):
    case = next(c for c in seed["test_cases"] if c["name"].startswith(letter))
    from_file = Snapshot(seed)
    from_db = build_snapshot(Brand.objects.get(slug="demo-skin-co"))

    args = (case["answers"], case["concerns"])
    assert recommend(from_db, *args).to_dict() == recommend(from_file, *args).to_dict()
    assert next_question(from_db, *args) == next_question(from_file, *args)
