"""Check, publish and copy quizzes. A published quiz never changes; edits make a new draft."""

import re

from django.db import transaction

from apps.quizzes.models import AnswerOption, OptionEffect, Question, Quiz, ResultRule
from skin_engine.conditions import validate_condition
from skin_engine.snapshot import Snapshot

from .snapshot import build_snapshot_data


class QuizInvalid(Exception):
    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = problems


def validate_quiz(quiz) -> list[str]:
    """Everything that can be wrong with a quiz, as a list of plain sentences."""
    if not quiz.questions.exists():
        return ["The quiz has no questions."]

    # The published quiz this one replaces must not be in the snapshot (it shares question codes).
    replaced = Quiz.objects.filter(
        brand=quiz.brand, kind=quiz.kind, concern=quiz.concern, status=Quiz.Status.PUBLISHED
    ).values_list("pk", flat=True)
    data = build_snapshot_data(
        quiz.brand,
        include_quiz_ids=[quiz.pk],
        exclude_quiz_ids=[pk for pk in replaced if pk != quiz.pk],
    )
    try:
        snapshot = Snapshot(data)
    except ValueError as error:  # two questions or options share a code
        return [str(error)]

    problems = []
    quiz_data = snapshot.quizzes[quiz.code]
    for question in quiz_data["questions"]:
        for problem in validate_condition(question["show_if"], snapshot):
            problems.append(f"{question['code']}: {problem}")
        if len(question["options"]) < 2:
            problems.append(f"{question['code']}: needs at least two answer options.")
        for option in question["options"]:
            for effect in option["effects"]:
                problem = _effect_problem(effect, snapshot, quiz)
                if problem:
                    problems.append(f"{option['code']}: {problem}")

    if quiz.kind == Quiz.Kind.CONCERN:
        rule = next((r for r in quiz_data["result_rules"] if r["kind"] == "band"), None)
        if rule is None:
            problems.append("A concern quiz needs a 'band' result rule (mild, moderate, severe).")
        elif not all("max" in b and "band" in b for b in rule.get("bands", [])) or not rule.get(
            "bands"
        ):
            problems.append("Each band needs a 'max' and a 'band' name.")
    return problems


def _effect_problem(effect, snapshot, quiz):
    kind, target = effect[0], effect[1]
    if kind == "score" and target not in snapshot.skin_types and target != "sensitive":
        return f"unknown skin type '{target}'"
    if kind == "severity":
        if target not in snapshot.concerns:
            return f"unknown concern '{target}'"
        if quiz.concern and target != quiz.concern.code:
            return f"severity must point at this quiz's concern ('{quiz.concern.code}')"
    if kind == "flag" and target not in snapshot.flags:
        return f"unknown flag '{target}'"
    if kind == "caution" and target not in snapshot.groups:
        return f"unknown caution group '{target}'"
    if kind == "require_step":
        if target not in snapshot.step_types:
            return f"unknown step '{target}'"
        if not 1 <= effect[2] <= 3:
            return "a required step needs a priority from 1 to 3"
    if kind == "red_flag" and not target.strip():
        return "a red flag needs a message"
    return None


@transaction.atomic
def publish_quiz(quiz):
    """Check a draft, archive the quiz it replaces, and publish it."""
    quiz.refresh_from_db()
    if not quiz.is_draft:
        raise QuizInvalid(["Only drafts can be published."])
    problems = validate_quiz(quiz)
    if problems:
        raise QuizInvalid(problems)
    others = Quiz.objects.filter(
        brand=quiz.brand, kind=quiz.kind, concern=quiz.concern, status=Quiz.Status.PUBLISHED
    ).exclude(pk=quiz.pk)
    for other in others:
        other.status = Quiz.Status.ARCHIVED
        other.save(update_fields=["status"])
    quiz.status = Quiz.Status.PUBLISHED
    quiz.save(update_fields=["status"])
    return quiz


@transaction.atomic
def duplicate_as_draft(quiz):
    """Copy a quiz (any status) into a new draft with the next version number."""
    siblings = Quiz.objects.filter(brand=quiz.brand, kind=quiz.kind, concern=quiz.concern)
    version = max(siblings.values_list("version", flat=True)) + 1
    base = re.sub(r"_v\d+$", "", quiz.code)
    code = f"{base}_v{version}"
    while Quiz.objects.filter(brand=quiz.brand, code=code).exists():
        version += 1
        code = f"{base}_v{version}"

    copy = Quiz.objects.create(
        brand=quiz.brand, code=code, kind=quiz.kind, concern=quiz.concern, version=version
    )
    for rule in quiz.result_rules.all():
        ResultRule.objects.create(
            quiz=copy, position=rule.position, kind=rule.kind, definition=rule.definition
        )
    for question in quiz.questions.all():
        new_question = Question.objects.create(
            quiz=copy,
            code=question.code,
            position=question.position,
            text=question.text,
            help_text=question.help_text,
            type=question.type,
            show_if=question.show_if,
            sensitive=question.sensitive,
            optional=question.optional,
            purpose=question.purpose,
        )
        for option in question.options.all():
            new_option = AnswerOption.objects.create(
                question=new_question,
                code=option.code,
                position=option.position,
                text=option.text,
                not_sure=option.not_sure,
            )
            for effect in option.effects.all():
                OptionEffect.objects.create(
                    option=new_option,
                    position=effect.position,
                    kind=effect.kind,
                    target=effect.target,
                    weight=effect.weight,
                )
    return copy
