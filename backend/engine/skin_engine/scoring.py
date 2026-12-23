"""Score how well a product fits what the user told us."""

from __future__ import annotations

from dataclasses import dataclass, field

from .cautions import Restrictions
from .conditions import Context, condition_ok
from .snapshot import Snapshot


@dataclass(frozen=True)
class ScoringConfig:
    """The numbers behind the scores. They come from the seed, so they can be tuned as data."""

    band_multiplier: dict[str, float] = field(default_factory=dict)
    position_cutoff: int = 5
    late_position_factor: float = 0.5
    care_penalty: float = 1.0

    @classmethod
    def from_snapshot(cls, snapshot: Snapshot) -> ScoringConfig:
        data = snapshot.scoring
        return cls(
            band_multiplier=dict(data.get("band_multiplier", {})),
            position_cutoff=data.get("position_cutoff", 5),
            late_position_factor=data.get("late_position_factor", 0.5),
            care_penalty=data.get("care_penalty", 1.0),
        )


@dataclass
class Match:
    """One helpful ingredient found in a product."""

    concern: str
    ingredient: str
    points: float
    reason: str


@dataclass
class ProductScore:
    total: float
    matches: list[Match] = field(default_factory=list)
    penalties: list[str] = field(default_factory=list)  # ingredients that cost points


def score_product(
    snapshot: Snapshot,
    product: dict,
    ctx: Context,
    restrictions: Restrictions,
    config: ScoringConfig,
) -> ProductScore:
    """points = (priority + boosts) x position factor x band multiplier, summed over matches."""
    position_of = {code: index for index, code in enumerate(product["ingredients"])}

    matches = []
    for rule in snapshot.concern_ingredients:
        if rule["effect"] != "seek" or rule["concern"] not in ctx.concerns:
            continue
        position = position_of.get(rule["ingredient"])
        if position is None or not condition_ok(rule["condition"], ctx):
            continue

        boost = sum(b["boost"] for b in rule.get("boosts", []) if condition_ok(b["condition"], ctx))
        position_factor = 1.0 if position < config.position_cutoff else config.late_position_factor
        band = ctx.bands.get(rule["concern"])
        multiplier = config.band_multiplier.get(band, 1.0)

        points = (rule["priority"] + boost) * position_factor * multiplier
        matches.append(Match(rule["concern"], rule["ingredient"], round(points, 4), rule["reason"]))

    penalties = [code for code in product["ingredients"] if code in restrictions.care_ingredients]
    total = sum(m.points for m in matches) - config.care_penalty * len(penalties)
    return ProductScore(round(total, 4), matches, penalties)
