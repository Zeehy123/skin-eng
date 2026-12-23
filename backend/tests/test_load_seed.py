import pytest
from django.core.management import CommandError, call_command

from apps.brands.models import Brand
from apps.catalogue.models import Product
from apps.knowledge.models import AdviceTip, CautionRule, Concern, ConcernIngredient, Ingredient
from apps.quizzes.models import Question, Quiz

pytestmark = pytest.mark.django_db


def counts():
    return {
        model.__name__: model.objects.count()
        for model in (
            Brand,
            Product,
            Ingredient,
            Concern,
            CautionRule,
            ConcernIngredient,
            AdviceTip,
            Quiz,
            Question,
        )
    }


def test_the_seed_loads(seeded, seed):
    assert counts() == {
        "Brand": 1,
        "Product": len(seed["products"]),
        "Ingredient": len(seed["ingredients"]),
        "Concern": len(seed["concerns"]),
        "CautionRule": len(seed["caution_rules"]),
        "ConcernIngredient": len(seed["concern_ingredients"]),
        "AdviceTip": len(seed["advice_tips"]),
        "Quiz": len(seed["quizzes"]),
        "Question": sum(len(q["questions"]) for q in seed["quizzes"]),
    }


def test_every_seed_quiz_is_published_after_loading(seeded):
    assert set(Quiz.objects.values_list("status", flat=True)) == {"published"}


def test_loading_twice_changes_nothing(seeded):
    before = counts()
    call_command("load_seed", verbosity=0)
    assert counts() == before


def test_a_missing_file_is_a_clear_error():
    with pytest.raises(CommandError, match="not found"):
        call_command("load_seed", "no_such_file.json")
