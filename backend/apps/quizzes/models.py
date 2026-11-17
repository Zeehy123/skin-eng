from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.brands.models import Brand
from apps.common.validators import validate_condition
from apps.knowledge.models import Concern


class Quiz(models.Model):
    class Kind(models.TextChoices):
        PROFILE = "profile", "Profile (asked once per session)"
        SKIN_TYPE = "skin_type", "Skin type"
        CONCERN = "concern", "Concern follow-up"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        ARCHIVED = "archived", "Archived"

    brand = models.ForeignKey(Brand, on_delete=models.CASCADE, related_name="quizzes")
    code = models.SlugField(max_length=80)
    kind = models.CharField(max_length=20, choices=Kind.choices)
    concern = models.ForeignKey(
        Concern, null=True, blank=True, on_delete=models.PROTECT, related_name="quizzes"
    )
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)

    class Meta:
        ordering = ["brand", "kind", "concern", "-version"]
        verbose_name_plural = "quizzes"
        constraints = [
            models.UniqueConstraint(fields=["brand", "code"], name="quiz_code_unique_per_brand"),
            models.CheckConstraint(
                condition=(
                    Q(kind="concern", concern__isnull=False)
                    | (~Q(kind="concern") & Q(concern__isnull=True))
                ),
                # | is OR, & is AND, ~ is NOT.
                name="quiz_concern_only_for_concern_kind",
                violation_error_message=(
                    "A concern quiz needs a concern; other kinds must not have one."
                ),
            ),
        ]

    def __str__(self):
        return f"{self.code} ({self.status})"


class Question(models.Model):
    class Type(models.TextChoices):
        SINGLE = "single", "One answer"
        MULTI = "multi", "Several answers"

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    code = models.SlugField(max_length=40)
    position = models.PositiveSmallIntegerField(default=0)
    text = models.TextField()
    help_text = models.TextField(blank=True)
    type = models.CharField(max_length=10, choices=Type.choices, default=Type.SINGLE)
    show_if = models.JSONField(default=dict, blank=True, validators=[validate_condition])
    sensitive = models.BooleanField(
        default=False, help_text="Health-related. Used during the session, then deleted."
    )
    optional = models.BooleanField(default=False)
    purpose = models.TextField(blank=True, help_text="Why we ask, shown for sensitive questions.")

    class Meta:
        ordering = ["quiz", "position"]
        constraints = [
            models.UniqueConstraint(fields=["quiz", "code"], name="question_code_unique_per_quiz")
        ]

    def __str__(self):
        return self.code


class AnswerOption(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="options")
    code = models.SlugField(max_length=40)
    position = models.PositiveSmallIntegerField(default=0)
    text = models.CharField(max_length=300)
    not_sure = models.BooleanField(
        default=False, help_text="A 'not sure' answer does not count as a real answer."
    )

    class Meta:
        ordering = ["question", "position"]
        constraints = [
            models.UniqueConstraint(
                fields=["question", "code"], name="option_code_unique_per_question"
            )
        ]

    def __str__(self):
        return self.code


class OptionEffect(models.Model):
    """What choosing an option does. The 'kind' decides what the target means."""

    class Kind(models.TextChoices):
        SCORE = "score", "Add to a skin type score (or 'sensitive')"
        SEVERITY = "severity", "Add to a concern's severity"
        FLAG = "flag", "Set a flag"
        CAUTION = "caution", "Switch on a caution group"
        REQUIRE_STEP = "require_step", "Require a routine step"
        RED_FLAG = "red_flag", "Red flag: refer to a professional"

    NEEDS_WEIGHT = {"score", "severity", "require_step"}

    option = models.ForeignKey(AnswerOption, on_delete=models.CASCADE, related_name="effects")
    position = models.PositiveSmallIntegerField(default=0)
    kind = models.CharField(max_length=20, choices=Kind.choices)
    target = models.CharField(
        max_length=500,
        help_text=(
            "A skin type, concern, flag, caution group or step code. For a red flag, the message."
        ),
    )
    weight = models.SmallIntegerField(
        null=True, blank=True, help_text="Points, or priority 1-3 for a required step."
    )

    class Meta:
        ordering = ["option", "position"]

    def __str__(self):
        return f"{self.kind} {self.target}"

    def clean(self):
        if self.kind in self.NEEDS_WEIGHT and self.weight is None:
            raise ValidationError({"weight": f"A '{self.kind}' effect needs a weight."})
        if self.kind not in self.NEEDS_WEIGHT and self.weight is not None:
            raise ValidationError({"weight": f"A '{self.kind}' effect takes no weight."})


class ResultRule(models.Model):
    class Kind(models.TextChoices):
        BAND = "band", "Severity bands"
        TIE_BREAK = "tie_break", "Close calls"
        CONFLICT = "conflict", "Conflicting signals"
        MIN_ANSWERS = "min_answers", "Minimum real answers"
        SENSITIVE_THRESHOLD = "sensitive_threshold", "Sensitivity threshold"
        OUTCOME = "outcome", "Outcome"

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="result_rules")
    position = models.PositiveSmallIntegerField(default=0)
    kind = models.CharField(max_length=30, choices=Kind.choices)
    definition = models.JSONField(default=dict)

    class Meta:
        ordering = ["quiz", "position"]

    def __str__(self):
        return f"{self.quiz.code}: {self.kind}"
