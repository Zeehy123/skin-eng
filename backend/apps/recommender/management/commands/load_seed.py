"""Load the demo seed file into the database."""

import json
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.brands.models import Brand
from apps.catalogue.models import Product, ProductIngredient
from apps.knowledge.models import (
    AdviceTip,
    CautionGroup,
    CautionRule,
    Concern,
    ConcernIngredient,
    Flag,
    Ingredient,
    RoutineTemplate,
    RoutineTemplateStep,
    SkinType,
    Source,
    StepType,
)
from apps.quizzes.models import AnswerOption, OptionEffect, Question, Quiz, ResultRule
from apps.recommender.publishing import QuizInvalid, publish_quiz


def _date(value):
    return date.fromisoformat(value) if value else None


class Command(BaseCommand):
    help = (
        "Load the demo seed (seed/skincare_seed_v1.json) into the database. "
        "Safe to run again: rows are updated, not duplicated. Caution rules and "
        "concern ingredient rules are replaced with the seed's version."
    )

    def add_arguments(self, parser):
        parser.add_argument("path", nargs="?", help="Seed file (default: settings.SEED_PATH)")

    @transaction.atomic
    def handle(self, *args, **options):
        path = Path(options["path"] or settings.SEED_PATH)
        if not path.exists():
            raise CommandError(f"Seed file not found: {path}")
        seed = json.loads(path.read_text(encoding="utf-8"))

        brand = self.brand(seed)
        self.vocabularies(seed)
        self.sources(seed)
        self.ingredients(seed)
        self.caution_groups(seed)
        self.caution_rules(seed)
        self.concerns(seed)
        self.concern_ingredients(seed)
        self.tips(seed)
        self.templates(seed)
        self.products(seed, brand)
        self.quizzes(seed, brand)
        self.stdout.write(self.style.SUCCESS(f"Loaded {path.name} for brand '{brand.slug}'."))

    def brand(self, seed):
        b = seed["brand"]
        brand, _ = Brand.objects.update_or_create(
            slug=b["slug"],
            defaults={
                "name": b["name"],
                "currency": b["currency"],
                "store_enabled": b["store_enabled"],
                "buy_mode": b["buy_mode"],
                "colours": b["colours"],
                "scoring": seed.get("scoring", {}),
            },
        )
        return brand

    def vocabularies(self, seed):
        vocab = seed["vocabularies"]
        for position, item in enumerate(vocab["skin_types"]):
            SkinType.objects.update_or_create(
                code=item["code"],
                defaults={
                    "name": item["name"],
                    "description": item["description"],
                    "identify": item["identify"],
                    "position": position,
                },
            )
        for item in vocab["flags"]:
            Flag.objects.update_or_create(code=item["code"], defaults={"name": item["name"]})
        for position, item in enumerate(vocab["step_types"]):
            StepType.objects.update_or_create(
                code=item["code"], defaults={"name": item["name"], "position": position}
            )

    def sources(self, seed):
        for code, s in seed["sources"].items():
            Source.objects.update_or_create(
                code=code,
                defaults={
                    "title": s["title"],
                    "publisher": s.get("publisher", ""),
                    "author": s.get("author", ""),
                    "medical_reviewer": s.get("medical_reviewer", ""),
                    "url": s.get("url", ""),
                    "updated": _date(s.get("updated")),
                    "accessed": _date(s.get("accessed")),
                    "note": s.get("note", ""),
                },
            )

    def ingredients(self, seed):
        for i in seed["ingredients"]:
            Ingredient.objects.update_or_create(
                code=i["code"],
                defaults={"name": i["name"], "functions": i["functions"], "aliases": i["aliases"]},
            )

    def caution_groups(self, seed):
        for g in seed["caution_groups"]:
            group, _ = CautionGroup.objects.update_or_create(
                code=g["code"], defaults={"name": g["name"], "forms": g["forms"]}
            )
            group.ingredients.set(Ingredient.objects.filter(code__in=g["ingredients"]))

    def caution_rules(self, seed):
        CautionRule.objects.all().delete()
        for position, r in enumerate(seed["caution_rules"]):
            CautionRule.objects.create(
                position=position,
                group=CautionGroup.objects.get(code=r["group"]),
                level=r["level"],
                condition=r["condition"],
                reason=r["reason"],
                source=Source.objects.get(code=r["source"]),
                needs_review=r["needs_review"],
            )

    def concerns(self, seed):
        for c in seed["concerns"]:
            concern, _ = Concern.objects.update_or_create(
                code=c["code"],
                defaults={
                    "name": c["name"],
                    "summary": c["summary"],
                    "causes": c["causes"],
                    "recognise": c["recognise"],
                    "needs_review": c["needs_review"],
                },
            )
            concern.sources.set(Source.objects.filter(code__in=c["sources"]))

    def concern_ingredients(self, seed):
        ConcernIngredient.objects.all().delete()
        for position, r in enumerate(seed["concern_ingredients"]):
            ConcernIngredient.objects.create(
                position=position,
                concern=Concern.objects.get(code=r["concern"]),
                ingredient=Ingredient.objects.get(code=r["ingredient"]),
                effect=r["effect"],
                priority=r["priority"],
                condition=r["condition"],
                boosts=r.get("boosts", []),
                reason=r["reason"],
                source=Source.objects.get(code=r["source"]),
                needs_review=r["needs_review"],
            )

    def tips(self, seed):
        for position, t in enumerate(seed["advice_tips"]):
            AdviceTip.objects.update_or_create(
                code=t["code"],
                defaults={
                    "position": position,
                    "concern": Concern.objects.get(code=t["concern"]) if t["concern"] else None,
                    "text": t["text"],
                    "condition": t["condition"],
                    "source": Source.objects.get(code=t["source"]),
                    "needs_review": t["needs_review"],
                },
            )

    def templates(self, seed):
        for position, t in enumerate(seed["routine_templates"]):
            template, _ = RoutineTemplate.objects.update_or_create(
                code=t["code"],
                defaults={
                    "position": position,
                    "priority": t["priority"],
                    "note": t.get("note", ""),
                    "condition": t["condition"],
                },
            )
            template.steps.all().delete()
            for step_position, s in enumerate(t["steps"]):
                RoutineTemplateStep.objects.create(
                    template=template,
                    position=step_position,
                    step=StepType.objects.get(code=s["step"]),
                    required=s["required"],
                    preferred_forms=s.get("preferred_forms", []),
                )

    def products(self, seed, brand):
        for p in seed["products"]:
            product, _ = Product.objects.update_or_create(
                brand=brand,
                code=p["code"],
                defaults={
                    "name": p["name"],
                    "step": StepType.objects.get(code=p["step"]),
                    "form": p["form"],
                    "price_kobo": p["price_kobo"],
                    "buy_url": p["buy_url"],
                    "active": p["active"],
                    "fictional": p["fictional"],
                },
            )
            product.skin_types.set(SkinType.objects.filter(code__in=p["skin_types"]))
            product.product_ingredients.all().delete()
            for position, code in enumerate(p["ingredients"]):
                ProductIngredient.objects.create(
                    product=product, ingredient=Ingredient.objects.get(code=code), position=position
                )

    def quizzes(self, seed, brand):
        for q in seed["quizzes"]:
            quiz = Quiz.objects.filter(brand=brand, code=q["code"]).first()
            if quiz is not None and not quiz.is_draft:
                self.stdout.write(f"  {quiz.code} is already {quiz.status}; left unchanged.")
                continue
            concern = Concern.objects.get(code=q["concern"]) if q["concern"] else None
            if quiz is None:
                quiz = Quiz.objects.create(
                    brand=brand,
                    code=q["code"],
                    kind=q["kind"],
                    concern=concern,
                    version=q["version"],
                )
            else:
                quiz.questions.all().delete()
                quiz.result_rules.all().delete()
            self.quiz_children(quiz, q)
            if q["status"] == "published":
                try:
                    publish_quiz(quiz)
                except QuizInvalid as error:
                    raise CommandError(f"{quiz.code} is not valid: {error}") from error

    def quiz_children(self, quiz, q):
        for position, rule in enumerate(q["result_rules"]):
            definition = {k: v for k, v in rule.items() if k != "kind"}
            ResultRule.objects.create(
                quiz=quiz, position=position, kind=rule["kind"], definition=definition
            )
        for position, item in enumerate(q["questions"]):
            question = Question.objects.create(
                quiz=quiz,
                code=item["code"],
                position=position,
                text=item["text"],
                help_text=item.get("help", ""),
                type=item["type"],
                show_if=item["show_if"],
                sensitive=item["sensitive"],
                optional=item["optional"],
                purpose=item.get("purpose", ""),
            )
            for option_position, o in enumerate(item["options"]):
                option = AnswerOption.objects.create(
                    question=question,
                    code=o["code"],
                    position=option_position,
                    text=o["text"],
                    not_sure=o["not_sure"],
                )
                for effect_position, e in enumerate(o["effects"]):
                    OptionEffect.objects.create(
                        option=option,
                        position=effect_position,
                        kind=e[0],
                        target=e[1],
                        weight=e[2] if len(e) > 2 else None,
                    )
