"""Load the knowledge snapshot and build lookup tables."""

from __future__ import annotations

import json
from pathlib import Path


class Snapshot:
    """Read-only view of everything the engine knows: rules, products, quizzes."""

    def __init__(self, data: dict):
        self.data = data
        vocab = data["vocabularies"]
        self.skin_types: list[str] = [t["code"] for t in vocab["skin_types"]]
        self.flags: set[str] = {f["code"] for f in vocab["flags"]}
        self.step_types: list[str] = [s["code"] for s in vocab["step_types"]]
        self.forms: set[str] = set(vocab["forms"])
        self.ingredients: dict[str, dict] = {i["code"]: i for i in data["ingredients"]}
        self.products: dict[str, dict] = {p["code"]: p for p in data["products"]}
        self.groups: dict[str, dict] = {g["code"]: g for g in data["caution_groups"]}
        self.concerns: dict[str, dict] = {c["code"]: c for c in data["concerns"]}
        self.quizzes: dict[str, dict] = {q["code"]: q for q in data["quizzes"]}
        self.caution_rules: list[dict] = data["caution_rules"]
        self.concern_ingredients: list[dict] = data["concern_ingredients"]
        self.tips: list[dict] = data["advice_tips"]
        self.templates: list[dict] = data["routine_templates"]
        self.scoring: dict = data.get("scoring", {})  # used from M1b onwards

        self.questions: dict[str, tuple[dict, dict]] = {}
        self.options: dict[str, tuple[dict, dict]] = {}
        for quiz in data["quizzes"]:
            for question in quiz["questions"]:
                _add_unique(self.questions, question["code"], (quiz, question))
                for option in question["options"]:
                    _add_unique(self.options, option["code"], (question, option))

    @classmethod
    def from_file(cls, path) -> Snapshot:
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def ingredient_name(self, code: str) -> str:
        """Short lower-case name for sentences: 'Panthenol (vitamin B5)' -> 'panthenol'."""
        return self.ingredients[code]["name"].split(" (")[0].lower()

    def quiz_by_kind(self, kind: str) -> dict | None:
        """The newest published quiz of a kind ('profile' or 'skin_type')."""
        return _latest(q for q in self.quizzes.values() if q["kind"] == kind)

    def concern_quiz(self, concern: str) -> dict | None:
        """The newest published follow-up quiz for one concern."""
        return _latest(
            q for q in self.quizzes.values() if q["kind"] == "concern" and q["concern"] == concern
        )


def _latest(quizzes) -> dict | None:
    published = [q for q in quizzes if q["status"] == "published"]
    return max(published, key=lambda q: q["version"], default=None)


def _add_unique(table: dict, key: str, value) -> None:
    if key in table:
        raise ValueError(f"Duplicate code in snapshot: {key}")
    table[key] = value
