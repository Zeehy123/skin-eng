"""Vocabularies that change rarely, so they live in code rather than in the database."""

FORMS = ["gel", "cream", "foaming", "lotion", "milk", "oil"]

FUNCTIONS = [
    "base",
    "humectant",
    "occlusive",
    "emollient",
    "barrier_lipid",
    "exfoliant",
    "physical_exfoliant",
    "retinoid",
    "brightener",
    "soothing",
    "antioxidant",
    "sunscreen_filter",
    "surfactant_mild",
    "surfactant_harsh",
    "emulsifier",
    "preservative",
    "fragrance",
    "colorant",
    "solvent",
    "essential_oil",
]

FORM_CHOICES = [(form, form.capitalize()) for form in FORMS]
