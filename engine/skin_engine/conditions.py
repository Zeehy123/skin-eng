"""One small language for 'only when ...' rules."""

from __future__ import annotations

from dataclasses import dataclass, field

KNOWN_KEYS = {
    "all_flags",
    "any_flags",
    "none_flags",
    "skin_types",
    "sensitive",
    "concerns",
    "concern_bands",
    "any_of",
}


@dataclass
class Context:
    """Everything a condition can ask about the user."""

    flags: set[str] = field(default_factory=set)
    skin_type: str | None = None
    sensitive: bool = False
    concerns: list[str] = field(default_factory=list)
    bands: dict[str, str] = field(default_factory=dict)


def condition_ok(cond: dict | None, ctx: Context) -> bool:
    """True if every key in the condition passes. An empty condition always passes."""
    if not cond:
        return True
    if "any_of" in cond and not any(condition_ok(sub, ctx) for sub in cond["any_of"]):
        return False
    if not set(cond.get("all_flags", [])) <= ctx.flags:
        return False
    any_flags = cond.get("any_flags")
    if any_flags and not (set(any_flags) & ctx.flags):
        return False
    if set(cond.get("none_flags", [])) & ctx.flags:
        return False
    skin_types = cond.get("skin_types")
    if skin_types and ctx.skin_type not in skin_types:
        return False
    if "sensitive" in cond and cond["sensitive"] != ctx.sensitive:
        return False
    concerns = cond.get("concerns")
    if concerns and not (set(concerns) & set(ctx.concerns)):
        return False
    for concern, bands in cond.get("concern_bands", {}).items():
        if ctx.bands.get(concern) not in bands:
            return False
    return True


def validate_condition(cond, snapshot) -> list[str]:
    """Return a list of problems (empty means the condition is valid)."""
    if not isinstance(cond, dict):
        return ["a condition must be an object"]
    problems = [f"unknown key: {key}" for key in cond if key not in KNOWN_KEYS]
    for key in ("all_flags", "any_flags", "none_flags"):
        problems += [
            f"unknown flag in {key}: {code}"
            for code in cond.get(key, [])
            if code not in snapshot.flags
        ]
    problems += [
        f"unknown skin type: {code}"
        for code in cond.get("skin_types", [])
        if code not in snapshot.skin_types
    ]
    problems += [
        f"unknown concern: {code}"
        for code in cond.get("concerns", [])
        if code not in snapshot.concerns
    ]
    problems += [
        f"unknown concern in concern_bands: {code}"
        for code in cond.get("concern_bands", {})
        if code not in snapshot.concerns
    ]
    if "sensitive" in cond and not isinstance(cond["sensitive"], bool):
        problems.append("sensitive must be true or false")
    for sub in cond.get("any_of", []):
        problems += validate_condition(sub, snapshot)
    return problems
