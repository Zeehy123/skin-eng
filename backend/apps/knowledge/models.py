"""The skincare knowledge base: what the engine reasons with."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.common.validators import (
    only_from,
    validate_boosts,
    validate_condition,
    validate_string_list,
)

from .vocab import FORMS, FUNCTIONS


class Source(models.Model):
    """Where a piece of content came from, so an expert knows what to check first."""

    code = models.SlugField(max_length=60, unique=True)
    title = models.CharField(max_length=300)
    publisher = models.CharField(max_length=200, blank=True)
    author = models.CharField(max_length=200, blank=True)
    medical_reviewer = models.CharField(max_length=200, blank=True)
    url = models.URLField(blank=True)
    updated = models.DateField(null=True, blank=True)
    accessed = models.DateField(null=True, blank=True)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


class Sourced(models.Model):
    """Adds 'where did this come from' and 'has an expert checked it' to a model."""

    source = models.ForeignKey(Source, on_delete=models.PROTECT, related_name="+")
    needs_review = models.BooleanField(
        default=True, help_text="Tick until an expert has checked this content."
    )

    class Meta:
        abstract = True


class SkinType(models.Model):
    code = models.SlugField(max_length=40, unique=True)
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    identify = models.TextField(blank=True, help_text="How a person can tell.")
    position = models.PositiveSmallIntegerField(
        default=0, help_text="Order matters: it breaks ties in the quiz."
    )

    class Meta:
        ordering = ["position", "code"]

    def __str__(self):
        return self.code


class Flag(models.Model):
    """A fact collected from answers, such as 'over_exfoliation'. Rules refer to flags by code."""

    code = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


class StepType(models.Model):
    code = models.SlugField(max_length=40, unique=True)
    name = models.CharField(max_length=80)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "code"]

    def __str__(self):
        return self.code


class Ingredient(models.Model):
    code = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    functions = models.JSONField(
        default=list,
        blank=True,
        validators=[only_from(FUNCTIONS)],
        help_text="What it does. Allowed: " + ", ".join(FUNCTIONS),
    )
    aliases = models.JSONField(
        default=list,
        blank=True,
        validators=[validate_string_list],
        help_text="Other names on labels, as a list of text values.",
    )

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


class CautionGroup(models.Model):
    """A named set of ingredients and product forms, such as 'exfoliating_acids'."""

    code = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=120)
    ingredients = models.ManyToManyField(Ingredient, blank=True, related_name="caution_groups")
    forms = models.JSONField(
        default=list,
        blank=True,
        validators=[only_from(FORMS)],
        help_text="Product forms in this group. Allowed: " + ", ".join(FORMS),
    )

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


class CautionRule(Sourced):
    """Switches a caution group on when its condition is true."""

    class Level(models.TextChoices):
        AVOID = "avoid", "Avoid"
        CARE = "use_with_care", "Use with care"

    position = models.PositiveSmallIntegerField(default=0, help_text="Order of the rules.")
    group = models.ForeignKey(CautionGroup, on_delete=models.CASCADE, related_name="rules")
    level = models.CharField(max_length=20, choices=Level.choices)
    condition = models.JSONField(default=dict, blank=True, validators=[validate_condition])
    reason = models.TextField(help_text="Shown to explain why a product was left out.")

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return f"{self.group.code}: {self.level}"


class Concern(models.Model):
    code = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=160)
    summary = models.TextField(blank=True)
    causes = models.JSONField(default=list, blank=True, validators=[validate_string_list])
    recognise = models.TextField(blank=True, help_text="How to recognise it.")
    sources = models.ManyToManyField(Source, blank=True, related_name="concerns")
    needs_review = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


class ConcernIngredient(Sourced):
    """One rule: for this concern, seek (or avoid) this ingredient, under this condition."""

    class Effect(models.TextChoices):
        SEEK = "seek", "Seek"
        AVOID = "avoid", "Avoid"

    position = models.PositiveSmallIntegerField(default=0, help_text="Order of the rules.")
    concern = models.ForeignKey(Concern, on_delete=models.CASCADE, related_name="ingredient_rules")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE, related_name="+")
    effect = models.CharField(max_length=10, choices=Effect.choices)
    priority = models.PositiveSmallIntegerField(
        default=2,
        validators=[MinValueValidator(1), MaxValueValidator(3)],
        help_text="1 to 3.",
    )
    condition = models.JSONField(default=dict, blank=True, validators=[validate_condition])
    boosts = models.JSONField(
        default=list,
        blank=True,
        validators=[validate_boosts],
        help_text='List of {"condition": {...}, "boost": number}.',
    )
    reason = models.TextField(help_text="Shown to the customer.")

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return f"{self.concern.code}: {self.effect} {self.ingredient.code}"


class AdviceTip(Sourced):
    code = models.SlugField(max_length=80, unique=True)
    position = models.PositiveSmallIntegerField(default=0, help_text="Order shown to customers.")
    concern = models.ForeignKey(
        Concern,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="tips",
        help_text="Leave empty for a tip that applies to every concern.",
    )
    text = models.TextField()
    condition = models.JSONField(default=dict, blank=True, validators=[validate_condition])

    class Meta:
        ordering = ["position", "code"]

    def __str__(self):
        return self.code


class RoutineTemplate(models.Model):
    code = models.SlugField(max_length=60, unique=True)
    position = models.PositiveSmallIntegerField(
        default=0, help_text="Breaks ties between templates of equal priority (lowest first)."
    )
    priority = models.PositiveSmallIntegerField(default=0, help_text="Highest matching wins.")
    note = models.CharField(max_length=200, blank=True)
    condition = models.JSONField(default=dict, blank=True, validators=[validate_condition])

    class Meta:
        ordering = ["position", "code"]

    def __str__(self):
        return self.code


class RoutineTemplateStep(models.Model):
    template = models.ForeignKey(RoutineTemplate, on_delete=models.CASCADE, related_name="steps")
    position = models.PositiveSmallIntegerField(default=0)
    step = models.ForeignKey(StepType, on_delete=models.PROTECT, related_name="+")
    required = models.BooleanField(default=False)
    preferred_forms = models.JSONField(
        default=list,
        blank=True,
        validators=[only_from(FORMS)],
        help_text="Best first. Allowed: " + ", ".join(FORMS),
    )

    class Meta:
        ordering = ["template", "position"]

    def __str__(self):
        return f"{self.template.code}: {self.step.code}"
