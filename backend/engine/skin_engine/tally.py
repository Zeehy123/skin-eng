"""Turn the answers a user gave into running totals."""

from __future__ import annotations

from dataclasses import dataclass, field

from .conditions import Context, condition_ok
from .snapshot import Snapshot


class AnswerError(ValueError):
    """The answers sent to the engine do not make sense."""


@dataclass
class Tally:
    scores: dict[str, int] = field(default_factory=dict)  # skin types and 'sensitive'
    severity: dict[str, int] = field(default_factory=dict)  # per concern
    flags: set[str] = field(default_factory=set)
    cautions: set[str] = field(default_factory=set)  # caution groups
    required_steps: dict[str, int] = field(default_factory=dict)  # step -> priority
    red_flags: list[str] = field(default_factory=list)
    real_answers: dict[str, int] = field(default_factory=dict)  # quiz code -> real answers

    def apply(self, effect: list) -> None:
        kind = effect[0]
        if kind == "score":
            self.scores[effect[1]] = self.scores.get(effect[1], 0) + effect[2]
        elif kind == "severity":
            self.severity[effect[1]] = self.severity.get(effect[1], 0) + effect[2]
        elif kind == "flag":
            self.flags.add(effect[1])
        elif kind == "caution":
            self.cautions.add(effect[1])
        elif kind == "require_step":
            self.required_steps[effect[1]] = max(self.required_steps.get(effect[1], 0), effect[2])
        elif kind == "red_flag":
            if effect[1] not in self.red_flags:
                self.red_flags.append(effect[1])
        else:
            raise ValueError(f"Unknown effect kind: {kind}")

    def merged(self, other: Tally) -> Tally:
        result = Tally()
        for part in (self, other):
            for key, value in part.scores.items():
                result.scores[key] = result.scores.get(key, 0) + value
            for key, value in part.severity.items():
                result.severity[key] = result.severity.get(key, 0) + value
            for key, value in part.real_answers.items():
                result.real_answers[key] = result.real_answers.get(key, 0) + value
            for key, value in part.required_steps.items():
                result.required_steps[key] = max(result.required_steps.get(key, 0), value)
            result.flags |= part.flags
            result.cautions |= part.cautions
            for message in part.red_flags:
                if message not in result.red_flags:
                    result.red_flags.append(message)
        return result


def tally_answers(
    snapshot: Snapshot,
    answers: dict,
    quiz_codes: list[str],
    ctx: Context | None = None,
) -> Tally:
    """Add up the effects of the chosen options in the given quizzes.

    answers maps a question code to an option code, or a list of option codes.
    If ctx is given, answers to questions whose show_if fails are ignored.
    """
    for question_code in answers:
        if question_code not in snapshot.questions:
            raise AnswerError(f"Unknown question: {question_code}")

    tally = Tally()
    for quiz_code in quiz_codes:
        quiz = snapshot.quizzes[quiz_code]
        for question in quiz["questions"]:
            chosen = answers.get(question["code"])
            if not chosen:
                continue
            if ctx is not None and not condition_ok(question["show_if"], ctx):
                continue
            options = _validated_options(snapshot, question, chosen)
            if any(not option["not_sure"] for option in options):
                tally.real_answers[quiz_code] = tally.real_answers.get(quiz_code, 0) + 1
            for option in options:
                for effect in option["effects"]:
                    tally.apply(effect)
    return tally


def _validated_options(snapshot: Snapshot, question: dict, chosen) -> list[dict]:
    if isinstance(chosen, str):
        chosen = [chosen]
    options = []
    for code in dict.fromkeys(chosen):  # drops duplicates, keeps order
        entry = snapshot.options.get(code)
        if entry is None or entry[0]["code"] != question["code"]:
            raise AnswerError(f"Option {code} does not belong to question {question['code']}")
        options.append(entry[1])
    if question["type"] == "single" and len(options) > 1:
        raise AnswerError(f"Question {question['code']} takes only one answer")
    if len(options) > 1 and any(option["not_sure"] for option in options):
        raise AnswerError(f"'Not sure' cannot be combined with other answers in {question['code']}")
    return options
