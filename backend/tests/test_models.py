import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from apps.catalogue.models import ProductIngredient
from apps.knowledge.models import CautionGroup, Concern, Concerningingredient, Ingredient
from apps.quizzes.models import AnswerOption, OptionEffect, Question, Quiz
from .factories import make_ingredient, make_brand, make_product, make_quiz, make_skin, make_source

pytestmark = pytest.mark.django_db


def test_ingredient_functions_must_come_from_the_vocabulary():
    good = Ingredient(code="glycerin", name="Glycerin", functions=["humectant"])
    good.full_clean()
    bad = Ingredient(code="x", name="X", functions=["magic"])
    with pytest.raises(ValidationError):
        bad.full_clean()


def test_caution_group_forms_must_be_real_forms():
    group = CautionGroup(code="g", name="G", forms=["spray"])
    with pytest.raises(ValidationError):
        group.full_clean()


def test_concern_ingredient_priority_and_condition_are_checked():
    concern = Concern.objects.create(code="dehydration", name="Dehydration")
    rule = Concerningingredient(
        concern=concern,
        ingredient=make_ingredient(),
        source=make_source(),
        effect="seek",
        priority=5,
        reason="Because.",
        condition={"any_flag": ["x"]},
    )
    with pytest.raises(ValidationError) as caught:
        rule.full_clean()
    assert {"priority", "condition"} <= set(caught.value.message_dict)


def test_product_code_is_unique_per_brand_but_not_across_brands():
    first = make_product(code="gel_cleanser")
    other_brand = make_brand(slug="other", name="Other")
    make_product(brand=other_brand, code="gel_cleanser")  # fine
    with pytest.raises(IntegrityError), transaction.atomic():
        make_product(brand=first.brand, code="gel_cleanser")


def test_label_positions_and_ingredients_cannot_repeat():
    product = make_product(ingredients=("water", "glycerin"))
    with pytest.raises(IntegrityError), transaction.atomic():
        ProductIngredient.objects.create(
            product=product, ingredient=make_ingredient("squalane"), position=0
        )
    with pytest.raises(IntegrityError), transaction.atomic():
        ProductIngredient.objects.create(
            product=product, ingredient=make_ingredient("glycerin"), position=5
        )


def test_product_label_comes_back_in_order():
    product = make_product(ingredients=("water", "glycerin", "squalane"))
    codes = [line.ingredient.code for line in product.product_ingredients.all()]
    assert codes == ["water", "glycerin", "squalane"]
    assert product.price_naira == 6500.0


def test_concern_quiz_needs_a_concern_and_others_must_not_have_one():
    brand = make_brand()
    concern = Concern.objects.create(code="dehydration", name="Dehydration")
    with pytest.raises(ValidationError):
        Quiz(brand=brand, code="a", kind="concern").full_clean()
    with pytest.raises(ValidationError):
        Quiz(brand=brand, code="b", kind="skin_type", concern=concern).full_clean()
    Quiz(brand=brand, code="c", kind="concern", concern=concern).full_clean()


def test_new_quizzes_start_as_drafts():
    assert make_quiz().status == "draft"


def test_question_and_option_codes_are_unique_inside_their_parent():
    quiz = make_quiz()
    question = Question.objects.create(quiz=quiz, code="st1", text="Q")
    with pytest.raises(IntegrityError), transaction.atomic():
        Question.objects.create(quiz=quiz, code="st1", text="Again")
    AnswerOption.objects.create(question=question, code="st1a", text="A")
    with pytest.raises(IntegrityError), transaction.atomic():
        AnswerOption.objects.create(question=question, code="st1a", text="B")


@pytest.mark.parametrize(
    ("kind", "weight", "ok"),
    [
        ("score", 3, True),
        ("score", None, False),
        ("severity", 2, True),
        ("require_step", None, False),
        ("flag", None, True),
        ("flag", 1, False),
        ("caution", None, True),
        ("red_flag", None, True),
    ],
)
def test_effect_weights(kind, weight, ok):
    quiz = make_quiz()
    question = Question.objects.create(quiz=quiz, code="q", text="Q")
    option = AnswerOption.objects.create(question=question, code="o", text="O")
    effect = OptionEffect(option=option, kind=kind, target="x", weight=weight)
    if ok:
        effect.full_clean()
    else:
        with pytest.raises(ValidationError):
            effect.full_clean()
