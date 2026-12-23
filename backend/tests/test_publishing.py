import pytest
from django.urls import reverse

from apps.brands.models import Brand
from apps.quizzes.models import AnswerOption, OptionEffect, Question, Quiz, QuizLockedError
from apps.recommender.publishing import (
    QuizInvalid,
    duplicate_as_draft,
    publish_quiz,
    validate_quiz,
)
from apps.recommender.snapshot import build_snapshot, build_snapshot_data
from skin_engine.engine import recommend

pytestmark = pytest.mark.django_db


@pytest.fixture
def skin_quiz(seeded):
    return Quiz.objects.get(code="skin_type_v1")


def test_a_published_quiz_cannot_be_changed(skin_quiz):
    skin_quiz.code = "renamed"
    with pytest.raises(QuizLockedError):
        skin_quiz.save()
    with pytest.raises(QuizLockedError):
        skin_quiz.delete()


def test_everything_inside_a_published_quiz_is_frozen(skin_quiz):
    question = skin_quiz.questions.first()
    question.text = "Changed"
    with pytest.raises(QuizLockedError):
        question.save()
    option = AnswerOption.objects.filter(question__quiz=skin_quiz).first()
    with pytest.raises(QuizLockedError):
        option.delete()
    effect = OptionEffect.objects.filter(option__question__quiz=skin_quiz).first()
    with pytest.raises(QuizLockedError):
        effect.save()
    with pytest.raises(QuizLockedError):
        Question.objects.create(quiz=skin_quiz, code="new", text="New")


def test_the_admin_shows_a_published_quiz_read_only(admin_client, skin_quiz):
    page = admin_client.get(reverse("admin:quizzes_quiz_change", args=[skin_quiz.pk]))
    assert page.status_code == 200
    assert b'name="_save"' not in page.content
    draft = duplicate_as_draft(skin_quiz)
    page = admin_client.get(reverse("admin:quizzes_quiz_change", args=[draft.pk]))
    assert b'name="_save"' in page.content


def test_duplicate_makes_an_identical_draft_with_the_next_version(skin_quiz):
    draft = duplicate_as_draft(skin_quiz)
    assert (draft.code, draft.version, draft.status) == ("skin_type_v2", 2, "draft")
    assert draft.questions.count() == skin_quiz.questions.count()
    assert (
        OptionEffect.objects.filter(option__question__quiz=draft).count()
        == OptionEffect.objects.filter(option__question__quiz=skin_quiz).count()
    )
    assert draft.result_rules.count() == skin_quiz.result_rules.count()


def test_a_draft_is_invisible_to_customers_until_published(skin_quiz):
    duplicate_as_draft(skin_quiz)
    brand = Brand.objects.get(slug="demo-skin-co")
    codes = [q["code"] for q in build_snapshot_data(brand)["quizzes"]]
    assert "skin_type_v2" not in codes


def test_publishing_replaces_the_old_version(skin_quiz, seed):
    draft = duplicate_as_draft(skin_quiz)
    publish_quiz(draft)
    skin_quiz.refresh_from_db()
    assert (skin_quiz.status, draft.status) == ("archived", "published")

    brand = Brand.objects.get(slug="demo-skin-co")
    snapshot = build_snapshot(brand)
    assert snapshot.quiz_by_kind("skin_type")["code"] == "skin_type_v2"
    case = next(c for c in seed["test_cases"] if c["name"].startswith("A"))
    assert recommend(snapshot, case["answers"], case["concerns"]).outcome == "recommend"


def test_publishing_a_draft_checks_every_rule_name(skin_quiz):
    draft = duplicate_as_draft(skin_quiz)
    effect = OptionEffect.objects.filter(option__question__quiz=draft, kind="score").first()
    effect.target = "no_such_skin"
    effect.save()
    with pytest.raises(QuizInvalid) as caught:
        publish_quiz(draft)
    assert "unknown skin type 'no_such_skin'" in str(caught.value)
    draft.refresh_from_db()
    assert draft.status == "draft"


def test_unknown_flags_and_bad_conditions_are_caught():
    # use the seed's concern quiz so flags and cautions exist
    from django.core.management import call_command

    call_command("load_seed", verbosity=0)
    draft = duplicate_as_draft(Quiz.objects.get(code="dehydration_v1"))
    flag = OptionEffect.objects.filter(option__question__quiz=draft, kind="flag").first()
    flag.target = "over_exfoliaton"
    flag.save()
    question = draft.questions.get(code="dh6")
    question.show_if = {"any_flags": ["nope"]}
    question.save()
    problems = validate_quiz(draft)
    assert any("unknown flag 'over_exfoliaton'" in p for p in problems)
    assert any("dh6" in p and "unknown flag in any_flags: nope" in p for p in problems)


def test_a_question_needs_two_options_and_a_concern_quiz_needs_bands(seeded):
    draft = duplicate_as_draft(Quiz.objects.get(code="hyperpigmentation_v1"))
    draft.questions.get(code="hp3").options.filter(code="hp3c").delete()
    draft.questions.get(code="hp3").options.filter(code="hp3b").delete()
    draft.result_rules.filter(kind="band").delete()
    problems = validate_quiz(draft)
    assert any("hp3" in p and "at least two" in p for p in problems)
    assert any("band" in p for p in problems)


def test_an_empty_quiz_cannot_be_published(seeded):
    brand = Brand.objects.get(slug="demo-skin-co")
    empty = Quiz.objects.create(brand=brand, code="empty", kind="profile", version=9)
    with pytest.raises(QuizInvalid, match="no questions"):
        publish_quiz(empty)


def test_the_admin_publish_action_works(admin_client, skin_quiz):
    draft = duplicate_as_draft(skin_quiz)
    response = admin_client.post(
        reverse("admin:quizzes_quiz_changelist"),
        {"action": "publish_selected", "_selected_action": [draft.pk]},
        follow=True,
    )
    assert b"is now published" in response.content
    draft.refresh_from_db()
    assert draft.status == "published"
