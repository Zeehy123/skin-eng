"""Write the human-readable parts: why a product, and which tips apply."""

from __future__ import annotations

from .conditions import Context, condition_ok
from .scoring import ProductScore
from .snapshot import Snapshot

MAX_REASONS = 3


def explain_pick(snapshot: Snapshot, score: ProductScore, ctx: Context) -> tuple[str, list[str]]:
    """Return (summary, reasons) for one product."""
    if not score.matches:
        text = f"Suits {ctx.skin_type} skin and avoids the ingredients we flagged for you."
        return text, [text]

    top = sorted(score.matches, key=lambda match: -match.points)[:MAX_REASONS]
    reasons = [match.reason for match in top]

    names_by_concern: dict[str, list[str]] = {}
    for match in top:
        name = snapshot.ingredient_name(match.ingredient)
        names_by_concern.setdefault(match.concern, []).append(name)

    clauses = []
    for concern, names in names_by_concern.items():
        verb = "helps" if len(names) == 1 else "help"
        concern_name = snapshot.concerns[concern]["name"].lower()
        clauses.append(f"{_join(names)}, which {verb} with {concern_name}")
    return "Contains " + "; ".join(clauses) + ".", reasons


def select_tips(snapshot: Snapshot, ctx: Context) -> list[dict]:
    """The advice tips that apply to this user's concerns and answers."""
    chosen = []
    for tip in snapshot.tips:
        if tip["concern"] is not None and tip["concern"] not in ctx.concerns:
            continue
        if condition_ok(tip["condition"], ctx):
            chosen.append(
                {
                    "code": tip["code"],
                    "text": tip["text"],
                    "source": tip["source"],
                    "needs_review": tip["needs_review"],
                }
            )
    return chosen


def _join(names: list[str]) -> str:
    """['a'] -> 'a'; ['a', 'b'] -> 'a and b'; ['a', 'b', 'c'] -> 'a, b and c'."""
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]
