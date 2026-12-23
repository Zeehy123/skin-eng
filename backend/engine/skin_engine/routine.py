"""Choose a routine template and fill each step with the best product."""

from __future__ import annotations

from dataclasses import dataclass, field

from .analysis import Analysis
from .conditions import Context, condition_ok
from .explain import explain_pick
from .scoring import ProductScore, ScoringConfig, score_product
from .snapshot import Snapshot

MAX_ALTERNATIVES = 9


@dataclass
class Pick:
    code: str
    name: str
    form: str
    price_kobo: int
    score: float
    summary: str
    reasons: list[str]


@dataclass
class RoutineStep:
    step: str
    required: bool
    priority: int
    pick: Pick | None
    alternatives: list[Pick] = field(default_factory=list)
    note: str | None = None


def choose_templates(snapshot: Snapshot, ctx: Context) -> list[dict]:
    """Every matching template tied at the highest priority, in the order they are listed."""
    matching = [t for t in snapshot.templates if condition_ok(t["condition"], ctx)]
    if not matching:
        raise ValueError("No routine template matches; add a default template (empty condition).")
    top = max(template["priority"] for template in matching)
    return [template for template in matching if template["priority"] == top]


def choose_template(snapshot: Snapshot, ctx: Context) -> dict:
    """The winning template (the first one if several tie)."""
    return choose_templates(snapshot, ctx)[0]


def _merge_templates(snapshot: Snapshot, templates: list[dict]) -> dict:
    """One template as it is. Several tied at the top (a user with two concerns) become one routine.

    The merged routine has every step any of them asks for, once, in the usual step order.
    """
    if len(templates) == 1:
        return templates[0]
    steps: dict[str, dict] = {}
    for template in templates:
        for spec in template["steps"]:
            existing = steps.get(spec["step"])
            if existing is None:
                steps[spec["step"]] = dict(spec)
                continue
            existing["required"] = existing.get("required", False) or spec.get("required", False)
            if not existing.get("preferred_forms") and spec.get("preferred_forms"):
                existing["preferred_forms"] = spec["preferred_forms"]
    order = {code: index for index, code in enumerate(snapshot.step_types)}
    ordered = sorted(steps.values(), key=lambda spec: order.get(spec["step"], len(order)))
    return {
        "code": "+".join(template["code"] for template in templates),
        "priority": templates[0]["priority"],
        "condition": {},
        "steps": ordered,
    }


def build_routine(
    snapshot: Snapshot, analysis: Analysis, eligible: list[str], config: ScoringConfig
) -> tuple[dict, list[RoutineStep]]:
    template = _merge_templates(snapshot, choose_templates(snapshot, analysis.ctx))
    specs = [dict(spec) for spec in template["steps"]]

    present = {spec["step"] for spec in specs}
    for step in sorted(analysis.tally.required_steps):  # steps the user's answers demand
        if step not in present:
            specs.append({"step": step, "required": True})

    routine = [_fill_step(snapshot, analysis, spec, eligible, config) for spec in specs]
    return template, routine


def _fill_step(
    snapshot: Snapshot, analysis: Analysis, spec: dict, eligible: list[str], config: ScoringConfig
) -> RoutineStep:
    ctx = analysis.ctx
    step = spec["step"]
    priority = analysis.tally.required_steps.get(step, 0)
    required = spec.get("required", False) or priority > 0
    preferred = spec.get("preferred_forms", [])

    scored = [
        (product, score_product(snapshot, product, ctx, analysis.restrictions, config))
        for product in (snapshot.products[code] for code in eligible)
        if product["step"] == step
    ]
    scored.sort(key=lambda pair: _rank_key(pair[0], pair[1], preferred))

    picks = [_make_pick(snapshot, product, score, ctx) for product, score in scored]
    if not picks:
        return RoutineStep(
            step, required, priority, None, note="No suitable product in this catalogue."
        )
    return RoutineStep(step, required, priority, picks[0], picks[1 : 1 + MAX_ALTERNATIVES])


def _rank_key(product: dict, score: ProductScore, preferred_forms: list[str]) -> tuple:
    """Best first: higher score, then preferred form, then cheaper, then code (for stability)."""
    form = product["form"]
    form_rank = preferred_forms.index(form) if form in preferred_forms else len(preferred_forms)
    return (-score.total, form_rank, product["price_kobo"] or float("inf"), product["code"])


def _make_pick(snapshot: Snapshot, product: dict, score: ProductScore, ctx: Context) -> Pick:
    summary, reasons = explain_pick(snapshot, score, ctx)
    return Pick(
        code=product["code"],
        name=product["name"],
        form=product["form"],
        price_kobo=product["price_kobo"],
        score=score.total,
        summary=summary,
        reasons=reasons,
    )
