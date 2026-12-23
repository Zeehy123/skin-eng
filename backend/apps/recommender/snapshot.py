"""Turn database rows into the dictionary the engine reads (the same shape as the seed file)."""

from django.db.models import Q

from apps.catalogue.models import Product
from apps.knowledge.models import (
    AdviceTip,
    CautionGroup,
    CautionRule,
    Concern,
    ConcernIngredient,
    Flag,
    Ingredient,
    RoutineTemplate,
    SkinType,
    Source,
    StepType,
)
from apps.knowledge.vocab import FORMS, FUNCTIONS
from apps.quizzes.models import Quiz
from skin_engine.snapshot import Snapshot


def build_snapshot(brand, **kwargs) -> Snapshot:
    return Snapshot(build_snapshot_data(brand, **kwargs))


def build_snapshot_data(brand, include_quiz_ids=(), exclude_quiz_ids=()) -> dict:
    """Everything the engine needs for one brand.

    Only published quizzes are included, plus any draft named in include_quiz_ids
    (used to check a draft before it is published).
    """
    return {
        "brand": {
            "slug": brand.slug,
            "name": brand.name,
            "currency": brand.currency,
            "store_enabled": brand.store_enabled,
            "buy_mode": brand.buy_mode,
            "colours": brand.colours,
        },
        "scoring": dict(brand.scoring),
        "sources": _sources(),
        "vocabularies": {
            "skin_types": [
                {
                    "code": t.code,
                    "name": t.name,
                    "description": t.description,
                    "identify": t.identify,
                }
                for t in SkinType.objects.all()
            ],
            "flags": [{"code": f.code, "name": f.name} for f in Flag.objects.all()],
            "step_types": [{"code": s.code, "name": s.name} for s in StepType.objects.all()],
            "forms": list(FORMS),
            "ingredient_functions": list(FUNCTIONS),
        },
        "ingredients": [
            {"code": i.code, "name": i.name, "functions": i.functions, "aliases": i.aliases}
            for i in Ingredient.objects.all()
        ],
        "caution_groups": _caution_groups(),
        "caution_rules": _caution_rules(),
        "concerns": _concerns(),
        "concern_ingredients": _concern_ingredients(),
        "advice_tips": _tips(),
        "routine_templates": _templates(),
        "products": _products(brand),
        "quizzes": _quizzes(brand, include_quiz_ids, exclude_quiz_ids),
    }


def _sources():
    result = {}
    for source in Source.objects.all():
        result[source.code] = {
            "title": source.title,
            "publisher": source.publisher,
            "author": source.author,
            "medical_reviewer": source.medical_reviewer,
            "url": source.url,
            "updated": source.updated.isoformat() if source.updated else None,
            "accessed": source.accessed.isoformat() if source.accessed else None,
            "note": source.note,
        }
    return result


def _caution_groups():
    groups = CautionGroup.objects.prefetch_related("ingredients")
    return [
        {
            "code": g.code,
            "name": g.name,
            "ingredients": sorted(i.code for i in g.ingredients.all()),
            "forms": g.forms,
        }
        for g in groups
    ]


def _caution_rules():
    rules = CautionRule.objects.select_related("group", "source")
    return [
        {
            "group": r.group.code,
            "level": r.level,
            "condition": r.condition,
            "reason": r.reason,
            "source": r.source.code,
            "needs_review": r.needs_review,
        }
        for r in rules
    ]


def _concerns():
    return [
        {
            "code": c.code,
            "name": c.name,
            "summary": c.summary,
            "causes": c.causes,
            "recognise": c.recognise,
            "sources": sorted(s.code for s in c.sources.all()),
            "needs_review": c.needs_review,
        }
        for c in Concern.objects.prefetch_related("sources")
    ]


def _concern_ingredients():
    rows = ConcernIngredient.objects.select_related("concern", "ingredient", "source")
    result = []
    for r in rows:
        item = {
            "concern": r.concern.code,
            "ingredient": r.ingredient.code,
            "effect": r.effect,
            "priority": r.priority,
            "condition": r.condition,
            "reason": r.reason,
            "source": r.source.code,
            "needs_review": r.needs_review,
        }
        if r.boosts:
            item["boosts"] = r.boosts
        result.append(item)
    return result


def _tips():
    return [
        {
            "code": t.code,
            "concern": t.concern.code if t.concern else None,
            "text": t.text,
            "condition": t.condition,
            "source": t.source.code,
            "needs_review": t.needs_review,
        }
        for t in AdviceTip.objects.select_related("concern", "source")
    ]


def _templates():
    result = []
    for template in RoutineTemplate.objects.prefetch_related("steps__step"):
        steps = []
        for step in template.steps.all():
            item = {"step": step.step.code, "required": step.required}
            if step.preferred_forms:
                item["preferred_forms"] = step.preferred_forms
            steps.append(item)
        item = {
            "code": template.code,
            "priority": template.priority,
            "condition": template.condition,
            "steps": steps,
        }
        if template.note:
            item["note"] = template.note
        result.append(item)
    return result


def _products(brand):
    products = (
        Product.objects.filter(brand=brand)
        .select_related("step")
        .prefetch_related("skin_types", "product_ingredients__ingredient")
    )
    return [
        {
            "code": p.code,
            "name": p.name,
            "fictional": p.fictional,
            "active": p.active,
            "step": p.step.code,
            "form": p.form,
            "price_kobo": p.price_kobo,
            "skin_types": sorted(t.code for t in p.skin_types.all()),
            "ingredients": [line.ingredient.code for line in p.product_ingredients.all()],
            "buy_url": p.buy_url,
            **({"image_url": p.image_url} if p.image_url else {}),
        }
        for p in products
    ]


def _quizzes(brand, include_ids, exclude_ids):
    quizzes = (
        Quiz.objects.filter(brand=brand)
        .filter(Q(status=Quiz.Status.PUBLISHED) | Q(pk__in=list(include_ids)))
        .exclude(pk__in=list(exclude_ids))
        .select_related("concern")
        .prefetch_related("questions__options__effects", "result_rules")
        .order_by("id")
    )
    return [_quiz(q) for q in quizzes]


def _quiz(quiz):
    questions = []
    for question in quiz.questions.all():
        options = []
        for option in question.options.all():
            effects = []
            for effect in option.effects.all():
                item = [effect.kind, effect.target]
                if effect.weight is not None:
                    item.append(effect.weight)
                effects.append(item)
            options.append(
                {
                    "code": option.code,
                    "text": option.text,
                    "not_sure": option.not_sure,
                    "effects": effects,
                }
            )
        item = {
            "code": question.code,
            "text": question.text,
            "type": question.type,
            "show_if": question.show_if,
            "sensitive": question.sensitive,
            "optional": question.optional,
            "options": options,
        }
        if question.help_text:
            item["help"] = question.help_text
        if question.purpose:
            item["purpose"] = question.purpose
        questions.append(item)
    return {
        "code": quiz.code,
        "kind": quiz.kind,
        "concern": quiz.concern.code if quiz.concern else None,
        "version": quiz.version,
        "status": quiz.status,
        "questions": questions,
        "result_rules": [{"kind": r.kind, **r.definition} for r in quiz.result_rules.all()],
    }
