"""Work out what must be avoided, and why."""

from __future__ import annotations

from dataclasses import dataclass, field

from .conditions import Context, condition_ok
from .snapshot import Snapshot
from .tally import Tally

AVOID = "avoid"
CARE = "use_with_care"


@dataclass
class Restrictions:
    groups: dict[str, str] = field(default_factory=dict)  # group -> level
    avoid_ingredients: dict[str, list[str]] = field(default_factory=dict)  # ingredient -> reasons
    avoid_forms: dict[str, list[str]] = field(default_factory=dict)  # form -> reasons
    care_ingredients: dict[str, list[str]] = field(default_factory=dict)  # ingredient -> reasons

    def avoided_groups(self) -> list[str]:
        return sorted(group for group, level in self.groups.items() if level == AVOID)


def compute_restrictions(snapshot: Snapshot, tally: Tally, ctx: Context) -> Restrictions:
    avoid_groups: dict[str, list[str]] = {}
    care_groups: dict[str, list[str]] = {}

    for group in sorted(tally.cautions):  # groups the quiz answers triggered directly
        avoid_groups.setdefault(group, []).append("Your quiz answers rule this out.")

    for rule in snapshot.caution_rules:  # groups triggered by flags, skin type or sensitivity
        if condition_ok(rule["condition"], ctx):
            target = avoid_groups if rule["level"] == AVOID else care_groups
            target.setdefault(rule["group"], []).append(rule["reason"])

    for group in avoid_groups:  # avoid always beats use-with-care
        care_groups.pop(group, None)

    result = Restrictions()
    result.groups = {**{g: CARE for g in care_groups}, **{g: AVOID for g in avoid_groups}}

    for code, reasons in avoid_groups.items():
        group = snapshot.groups[code]
        for ingredient in group["ingredients"]:
            result.avoid_ingredients.setdefault(ingredient, []).extend(reasons)
        for form in group["forms"]:
            result.avoid_forms.setdefault(form, []).extend(reasons)

    for code, reasons in care_groups.items():
        for ingredient in snapshot.groups[code]["ingredients"]:
            result.care_ingredients.setdefault(ingredient, []).extend(reasons)

    for rule in snapshot.concern_ingredients:  # 'avoid' rows written per concern
        if (
            rule["effect"] == AVOID
            and rule["concern"] in ctx.concerns
            and condition_ok(rule["condition"], ctx)
        ):
            result.avoid_ingredients.setdefault(rule["ingredient"], []).append(rule["reason"])
    return result
