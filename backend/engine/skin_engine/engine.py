"""The front door: answers in, a complete recommendation out."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .analysis import RECOMMEND, analyse
from .eligibility import exclusion_reasons
from .explain import select_tips
from .routine import RoutineStep, build_routine
from .scoring import ScoringConfig
from .snapshot import Snapshot


@dataclass
class Result:
    outcome: str  # "recommend", "refer_to_professional" or "needs_more_answers"
    skin_type: str | None
    runner_up: str | None
    confidence: str | None
    sensitive: bool
    concerns: list[str]
    bands: dict[str, str]
    flags: list[str]
    template: str | None = None
    routine: list[RoutineStep] = field(default_factory=list)
    tips: list[dict] = field(default_factory=list)
    excluded: dict[str, list[str]] = field(default_factory=dict)  # product -> reasons
    referral_reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Plain dictionaries and lists only, so it can be sent as JSON."""
        return asdict(self)


def recommend(
    snapshot: Snapshot,
    answers: dict,
    concerns: list[str],
    declared_skin_type: str | None = None,
    declared_sensitive: bool = False,
) -> Result:
    analysis = analyse(snapshot, answers, concerns, declared_skin_type, declared_sensitive)
    profile = analysis.profile
    result = Result(
        outcome=analysis.outcome,
        skin_type=profile.skin_type,
        runner_up=profile.runner_up,
        confidence=profile.confidence,
        sensitive=profile.sensitive,
        concerns=list(concerns),
        bands=dict(analysis.ctx.bands),
        flags=sorted(analysis.ctx.flags),
    )
    if analysis.outcome != RECOMMEND:
        result.referral_reasons = list(analysis.referral_reasons)
        return result

    ctx, restrictions = analysis.ctx, analysis.restrictions
    eligible = []
    for code, product in snapshot.products.items():
        reasons = exclusion_reasons(snapshot, product, ctx, restrictions)
        if reasons:
            result.excluded[code] = reasons
        else:
            eligible.append(code)

    config = ScoringConfig.from_snapshot(snapshot)
    template, routine = build_routine(snapshot, analysis, eligible, config)
    result.template = template["code"]
    result.routine = routine
    result.tips = select_tips(snapshot, ctx)
    result.warnings = [
        f"No suitable product for the {step.step} step."
        for step in routine
        if step.pick is None and step.required
    ]
    return result
