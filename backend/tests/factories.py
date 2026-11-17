"""Tiny helpers that create the rows tests need."""

from apps.brands.models import Brand
from apps.catalogue.models import Product, ProductIngredient
from apps.knowledge.models import Ingredient, SkinType, Source, StepType
from apps.quizzes.models import Quiz


def make_brand(**kw):
    return Brand.objects.create(slug=kw.pop("slug", "demo"), name=kw.pop("name", "Demo"), **kw)


def make_source(code="general"):
    return Source.objects.get_or_create(code=code, defaults={"title": code})[0]


def make_step(code="cleanser", position=0):
    return StepType.objects.get_or_create(code=code, defaults={"name": code, "position": position})[
        0
    ]


def make_skin(code="dry", position=1):
    return SkinType.objects.get_or_create(code=code, defaults={"name": code, "position": position})[
        0
    ]


def make_ingredient(code="glycerin", **kw):
    return Ingredient.objects.get_or_create(code=code, defaults={"name": code, **kw})[0]


def make_product(brand=None, code="gel_cleanser", ingredients=("water", "glycerin"), **kw):
    brand = brand or make_brand()
    product = Product.objects.create(
        brand=brand,
        code=code,
        name=kw.pop("name", code),
        step=kw.pop("step", None) or make_step(),
        form=kw.pop("form", "gel"),
        price_kobo=kw.pop("price_kobo", 650000),
        **kw,
    )
    product.skin_types.add(make_skin())
    for position, ingredient_code in enumerate(ingredients):
        ProductIngredient.objects.create(
            product=product, ingredient=make_ingredient(ingredient_code), position=position
        )
    return product


def make_quiz(brand=None, **kw):
    return Quiz.objects.create(
        brand=brand or make_brand(),
        code=kw.pop("code", "skin_type_v1"),
        kind=kw.pop("kind", "skin_type"),
        **kw,
    )
