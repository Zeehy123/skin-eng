from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
from apps.common.validators import (
    only_from,
    validate_condition,
    validate_boosts,
    validate_string_list,
)
from .vocab import FORMS, FUNCTIONS


# Stores citation metadata for a source.
# Fields like title, publisher, author, url, updated, accessed, and note.
# This is the “where did this knowledge come from?” record.
class Source(models.Model):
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


# An abstract base model used by several rule models.
# Adds:
# source = the source of the fact/rule
# needs_review = whether an expert still needs to check it
# This is a common pattern for medical/health content, where review status matters.
class Sourced(models.Model):
    source = models.ForeignKey(Source, on_delete=models.PROTECT, related_name="+")
    needs_review = models.BooleanField(
        default=True, help_text="Tick until an expert has checked this content"
    )

    class Meta:
        abstract = True


# SkinType
# Represents skin categories like dry/oily/combination/etc.
# Has code, name, description, identify, and position.
# position helps enforce ordering when ties occur.
class SkinType(models.Model):
    code = models.SlugField(max_length=40, unique=True)
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    identify = models.TextField(blank=True, help_text="How a person can tell.")
    position = models.PositiveSmallIntegerField(
        default=0, help_text="Order matters: It breaks ties in the quiz."
    )

    class Meta:
        ordering = ["position", "code"]

    def __str__(self):
        return self.code


# Represents boolean-style flags or user profile markers.
# Example: a personal flag like “sensitive skin” or “history of irritation”.
# code is the stable identifier; name is human-facing.
class Flag(models.Model):
    code = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=60)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


# Represents steps in a routine, such as cleanser, toner, serum, moisturizer, SPF.
# Includes ordering via position.
class StepType(models.Model):
    code = models.SlugField(max_length=40, unique=True)
    name = models.CharField(max_length=80)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "code"]

    def __str__(self):
        return self.code


# Stores ingredient definitions.
# functions is a JSON list of roles, such as humectant, retinoid, exfoliant, etc.
# aliases stores alternate names found on labels.
class Ingredient(models.Model):
    code = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    functions = models.JSONField(
        default=list,
        blank=True,
        validators=[only_from(FUNCTIONS)],
        help_text="What is does. Allowed:" + ",".join(FUNCTIONS),
    )
    aliases = models.JSONField(
        default=list,
        blank=True,
        validators=[validate_string_list],
        help_text="Other names on labels, as a lust of text values",
    )

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


# Groups related ingredients that should be treated similarly.
# ingredients is a many-to-many relation to ingredients.
# forms is a JSON list of allowed product forms such as gel, cream, lotion, etc.
class CautionGroup(models.Model):
    code = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=120)
    ingredients = models.ManyToManyField(Ingredient, blank=True, related_name="caution_groups")
    forms = models.JSONField(
        default=list,
        blank=True,
        validators=[only_from(FORMS)],
        help_text="Product forms in this group.Allowed: " + ",".join(FORMS),
    )

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


# A rule that says “if a condition matches, warn or avoid something.”
# Inherits from Sourced.
# Fields:
# group = which caution group this rule belongs to
# level = either avoid or use_with_care
# condition = structured rule criteria (JSON)
# reason = explanation shown to the user
# This is one of the core “decision rules” in the app.
class CautionRule(Sourced):
    class Level(models.TextChoices):
        AVOID = "avoid", "Avoid"
        CARE = "use_with_care", "USE with care"

    group = models.ForeignKey(CautionGroup, on_delete=models.CASCADE, related_name="rules")
    level = models.CharField(max_length=20, choices=Level.choices)
    condition = models.JSONField(default=dict, blank=True, validators=[validate_condition])
    reason = models.TextField(help_text="Shown tp explain why a product was left out")

    def __str__(self):
        return f"{self.group.code}:{self.level}"


# Represents skin concerns such as acne, dryness, redness, pigmentation, etc.
# Has sources, causes, recognition text, and review flag.
# sources relates concerns to reference documents.
class Concern(models.Model):
    code = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=160)
    summary = models.TextField(blank=True)
    causes = models.JSONField(default=list, blank=True, validators=[validate_string_list])
    recognise = models.TextField(blank=True, help_text="How to recognise it")
    sources = models.ManyToManyField(Source, blank=True, related_name="concerns")
    needs_review = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


class Concerningingredient(Sourced):
    class Effect(models.TextChoices):
        SEEK = "seek", "Seek"
        AVOID = "avoid", "Avoid"

    concern = models.ForeignKey(Concern, on_delete=models.CASCADE, related_name="ingredient_rules")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE, related_name="+")
    effect = models.CharField(max_length=10, choices=Effect.choices)
    priority = models.PositiveSmallIntegerField(
        default=2,
        validators=[MinValueValidator(1), MaxValueValidator(3)],
        help_text="1 to 3",
    )
    condition = models.JSONField(default=dict, blank=True, validators=[validate_condition])
    boosts = models.JSONField(
        default=list,
        blank=True,
        validators=[validate_boosts],
        help_text='List of {"condition":{...},"boost":number.}',
    )
    reason = models.TextField(help_text="Shown to the customer.")

    class Meta:
        ordering = ["concern__code", "effect", "-priority", "ingredient__code"]

    def __str__(self):
        return f"{self.concern.code}:{self.effect}{self.ingredient.code}"


# General advice for a concern.
# Can be global or concern-specific.
# condition determines when it applies.
# text is the actual advice shown to the user.
class AdviceTip(Sourced):
    code = models.SlugField(max_length=80, unique=True)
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
        ordering = ["code"]

    def __str__(self):
        return self.code


# A reusable routine pattern.
# priority decides which template wins when several match.
# condition is the matching logic.
# note is optional metadata.
class RoutineTemplate(models.Model):
    code = models.SlugField(max_length=80, unique=True)
    priority = models.PositiveSmallIntegerField(default=0, help_text="Highest matching wins.")
    note = models.CharField(max_length=200, blank=True)
    condition = models.JSONField(default=dict, blank=True, validators=[validate_condition])

    class Meta:
        ordering = ["-priority", "code"]

    def __str__(self):
        return self.code


# Defines each item in a routine template.
# template = the routine
# step = a step type like cleanser, serum, moisturizer
# position = order
# required = whether this step is mandatory
# preffered_forms = preferred product forms
class RoutineTemplateStep(models.Model):
    template = models.ForeignKey(RoutineTemplate, on_delete=models.CASCADE, related_name="steps")
    position = models.PositiveSmallIntegerField(default=0)
    step = models.ForeignKey(StepType, on_delete=models.PROTECT, related_name="+")
    required = models.BooleanField(default=False)
    preffered_forms = models.JSONField(
        default=list,
        blank=True,
        validators=[only_from(FORMS)],
        help_text="Best first.Allowed:" + ",".join(FORMS),
    )

    class Meta:
        ordering = ["template", "position"]

    def __str__(self):
        return f"{self.template.code}:{self.step.code}"
