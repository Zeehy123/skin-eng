import json

import pytest
from django.apps import apps as django_apps
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return APIClient()


def case_of(seed, letter):
    return next(c for c in seed["test_cases"] if c["name"].startswith(letter))


def test_the_api_says_so_when_nothing_is_set_up(client):
    response = client.get("/api/meta/")
    assert response.status_code == 503
    assert "load_seed" in response.json()["detail"]


def test_meta_describes_the_brand_and_choices(client, seeded):
    data = client.get("/api/meta/").json()
    assert data["brand"]["name"].startswith("Demo Skin Co")
    assert [t["code"] for t in data["skin_types"]] == ["normal", "dry", "oily", "combination"]
    assert {c["code"] for c in data["concerns"]} == {"hyperpigmentation", "dehydration"}
    assert [s["code"] for s in data["step_types"]][0] == "cleanser"
    assert "not medical advice" in data["disclaimer"]


def test_the_first_question_never_exposes_scoring(client, seeded):
    response = client.post("/api/quiz/next/", {"answers": {}, "concerns": []}, format="json")
    data = response.json()
    assert data["status"] == "question"
    assert data["question"]["code"] == "pf1"
    assert "effects" not in json.dumps(data)


def test_next_follows_the_answers(client, seeded):
    body = {"answers": {"pf1": []}, "concerns": []}
    assert client.post("/api/quiz/next/", body, format="json").json()["question"]["code"] == "st1"


def test_recommend_returns_a_complete_routine(client, seeded, seed):
    case = case_of(seed, "A")
    body = {"answers": case["answers"], "concerns": case["concerns"]}
    data = client.post("/api/recommend/", body, format="json").json()

    assert data["outcome"] == "recommend"
    assert data["skin_type_info"]["name"] == "Combination"
    assert data["concern_info"] == [
        {"code": "dehydration", "name": "Dehydration", "band": "severe"}
    ]
    picks = {s["step"]: s["pick"]["code"] for s in data["routine"]}
    assert picks == case["expected_routine"]["picks"]
    assert all(s["pick"]["buy_url"].startswith("https://") for s in data["routine"])
    excluded = {e["code"]: e for e in data["excluded"]}
    assert excluded["foam_cleanser"]["name"] == "Fresh Foaming Gel Cleanser"
    assert excluded["foam_cleanser"]["reasons"]
    assert "not medical advice" in data["disclaimer"]


def test_a_red_flag_returns_no_products(client, seeded, seed):
    case = case_of(seed, "C")
    body = {"answers": case["answers"], "concerns": case["concerns"]}
    data = client.post("/api/recommend/", body, format="json").json()
    assert data["outcome"] == "refer_to_professional"
    assert data["routine"] == []
    assert "see a doctor" in data["referral_reasons"][0]


def test_a_declared_skin_type_is_accepted(client, seeded):
    body = {
        "answers": {"hp3": ["hp3b"], "hp6": ["hp6a"]},
        "concerns": ["hyperpigmentation"],
        "declared_skin_type": "oily",
    }
    data = client.post("/api/recommend/", body, format="json").json()
    assert (data["outcome"], data["skin_type"], data["confidence"]) == (
        "recommend",
        "oily",
        "declared",
    )


@pytest.mark.parametrize(
    "body",
    [
        {"answers": {}, "concerns": ["acne"]},  # unknown concern
        {"answers": {"st1": ["st2a"]}, "concerns": []},  # option from another question
        {"answers": {"zz9": ["a"]}, "concerns": []},  # unknown question
        {"answers": {"st1": "st1a"}, "concerns": []},  # answers must be lists
        {"answers": {}, "concerns": ["a"] * 7},  # too many concerns
        {"answers": {}, "concerns": [], "declared_skin_type": "purple"},
    ],
)
def test_bad_requests_get_a_clear_400(client, seeded, body):
    for url in ("/api/quiz/next/", "/api/recommend/"):
        response = client.post(url, body, format="json")
        assert response.status_code == 400, (url, body)


def test_answers_are_never_stored(client, seeded, seed):
    def rows():
        return sum(model.objects.count() for model in django_apps.get_models())

    case = case_of(seed, "B")
    before = rows()
    client.post(
        "/api/recommend/", {"answers": case["answers"], "concerns": case["concerns"]}, format="json"
    )
    assert rows() == before


def test_the_api_schema_builds(client):
    assert client.get("/api/schema/").status_code == 200
