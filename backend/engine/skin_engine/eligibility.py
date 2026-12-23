"""Decide whether a product may be recommended at all, and say why not."""

from __future__ import annotations

from .cautions import Restrictions
from .conditions import Context
from .snapshot import Snapshot


def exclusion_reasons(
    snapshot: Snapshot, product: dict, ctx: Context, restrictions: Restrictions
) -> list[str]:
    """An empty list means the product is eligible. Otherwise every reason is listed."""
    reasons = []
    if not product.get("active", True):
        reasons.append("Not currently available.")
    if ctx.skin_type not in product["skin_types"]:
        reasons.append(f"Not designed for {ctx.skin_type} skin.")
    for code in product["ingredients"]:
        name = snapshot.ingredient_name(code)
        for why in restrictions.avoid_ingredients.get(code, []):
            reasons.append(f"Contains {name}. {why}")
    for why in restrictions.avoid_forms.get(product["form"], []):
        reasons.append(f"It is a {product['form']} product. {why}")
    return list(dict.fromkeys(reasons))  # remove repeats, keep order
