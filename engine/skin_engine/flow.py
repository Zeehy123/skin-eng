"""Decide which question to ask next, so a client never has to know the rules."""

from __future__ import annotations

from .conditions import Context, condition_ok
from .interpret import interpret_skin
from .snapshot import Snapshot
from .tally import AnswerError, tally_answers


def next_question(
    snapshot: Snapshot,
    answers: dict,
    concerns: list[str],
    declared_skin_type: str | None = None,
) -> dict:
    """Return the next unanswered question, or say the quiz is finished.

    A question counts as answered as soon as its code is in `answers`, even with an
    empty list (that is how a client skips an optional question). Scores and other
    effects are never included in what is returned.
    """
    for concern in concerns:
        if concern not in snapshot.concerns:
            raise AnswerError(f"Unknown concern: {concern}")
        if snapshot.concern_quiz(concern) is None:
            raise AnswerError(f"No published quiz for concern: {concern}")

    profile_quiz = snapshot.quiz_by_kind("profile")
    skin_quiz = snapshot.quiz_by_kind("skin_type")
    base_quizzes = [q for q in (profile_quiz, skin_quiz) if q]
    base = tally_answers(snapshot, answers, [q["code"] for q in base_quizzes])
    profile = interpret_skin(snapshot, base, declared_skin_type)

    ordered = [profile_quiz] if profile_quiz else []
    if skin_quiz and not declared_skin_type:
        ordered.append(skin_quiz)
    concern_quizzes = [snapshot.concern_quiz(concern) for concern in concerns]
    ordered += concern_quizzes

    early = Context(
        flags=set(base.flags),
        skin_type=profile.skin_type,
        sensitive=profile.sensitive,
        concerns=list(concerns),
    )
    extra = tally_answers(snapshot, answers, [q["code"] for q in concern_quizzes], early)
    full = Context(
        flags=base.flags | extra.flags,
        skin_type=profile.skin_type,
        sensitive=profile.sensitive,
        concerns=list(concerns),
    )

    pending = None
    answered = total = 0
    for quiz in ordered:
        ctx = full if quiz["kind"] == "concern" else Context()
        for question in quiz["questions"]:
            if not condition_ok(question["show_if"], ctx):
                continue
            total += 1
            if question["code"] in answers:
                answered += 1
            elif pending is None:
                pending = (quiz, question)

    progress = {"answered": answered, "total": total}
    if pending is None:
        return {"status": "done", "progress": progress}
    quiz, question = pending
    return {
        "status": "question",
        "quiz": quiz["code"],
        "kind": quiz["kind"],
        "concern": quiz["concern"],
        "question": _public(question),
        "progress": progress,
    }


def _public(question: dict) -> dict:
    """What a client may see: text and options, never the scoring behind them."""
    return {
        "code": question["code"],
        "text": question["text"],
        "help": question.get("help", ""),
        "type": question["type"],
        "optional": question["optional"],
        "sensitive": question["sensitive"],
        "purpose": question.get("purpose", ""),
        "options": [
            {"code": o["code"], "text": o["text"], "not_sure": o["not_sure"]}
            for o in question["options"]
        ],
    }
