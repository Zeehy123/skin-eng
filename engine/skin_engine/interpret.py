"""Turn totals into meaning: skin type, sensitivity and concern severity."""

from __future__ import annotations

from dataclasses import dataclass

from .snapshot import Snapshot
from .tally import AnswerError, Tally


@dataclass
class SkinProfile:
    outcome: str  # "ok" or "needs_more_answers"
    skin_type: str | None
    runner_up: str | None
    confidence: str | None  # "declared", "high", "medium" or "low"
    sensitive: bool
    scores: dict[str, int]


def interpret_skin(
    snapshot: Snapshot,
    tally: Tally,
    declared: str | None = None,
    declared_sensitive: bool = False,
) -> SkinProfile:
    quiz = snapshot.quiz_by_kind("skin_type")
    rules = {rule["kind"]: rule for rule in quiz["result_rules"]} if quiz else {}

    threshold = rules.get("sensitive_threshold", {}).get("at_least", 3)
    sensitive = declared_sensitive or tally.scores.get("sensitive", 0) >= threshold

    if declared:
        if declared not in snapshot.skin_types:
            raise AnswerError(f"Unknown skin type: {declared}")
        return SkinProfile("ok", declared, None, "declared", sensitive, {})

    scores = {skin: tally.scores.get(skin, 0) for skin in snapshot.skin_types}
    real = tally.real_answers.get(quiz["code"], 0) if quiz else 0
    minimum = rules.get("min_answers", {}).get("min", 0)
    if real < minimum or max(scores.values()) == 0:
        return SkinProfile("needs_more_answers", None, None, None, sensitive, scores)

    order = snapshot.skin_types
    ranked = sorted(order, key=lambda skin: (-scores[skin], order.index(skin)))
    top, second = ranked[0], ranked[1]
    margin = scores[top] - scores[second]

    conflict = rules.get("conflict")
    if conflict and _conflict_met(conflict["if"], scores):
        result = conflict["result"]
        others = [skin for skin in ranked if skin != result]
        return SkinProfile("ok", result, others[0], "medium", sensitive, scores)

    within = rules.get("tie_break", {}).get("within", 0)
    runner_up = second if margin <= within else None
    confidence = "high" if margin >= 4 else "medium" if margin >= 2 else "low"
    return SkinProfile("ok", top, runner_up, confidence, sensitive, scores)


def _conflict_met(condition: dict, scores: dict[str, int]) -> bool:
    """Keys look like 'oily_at_least': 3, meaning scores['oily'] >= 3."""
    suffix = "_at_least"
    return all(scores.get(key[: -len(suffix)], 0) >= value for key, value in condition.items())


def concern_bands(snapshot: Snapshot, tally: Tally, concerns: list[str]) -> dict[str, str]:
    """Turn each concern's severity total into a band such as 'mild' or 'severe'."""
    bands = {}
    for concern in concerns:
        quiz = snapshot.concern_quiz(concern)
        if quiz is None:
            raise AnswerError(f"No published quiz for concern: {concern}")
        rule = next((r for r in quiz["result_rules"] if r["kind"] == "band"), None)
        if rule is None:
            continue
        total = tally.severity.get(concern, 0)
        bands[concern] = next(
            (b["band"] for b in rule["bands"] if total <= b["max"]), rule["bands"][-1]["band"]
        )
    return bands
