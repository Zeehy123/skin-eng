from django.db import models

from apps.common.validators import validate_scoring


# Represents a skincare brand and how the storefront should handle it.
class Brand(models.Model):
    # The checkout flow for this brand.
    class BuyMode(models.TextChoices):
        CART = "cart", "Own cart and checkout"
        EXTERNAL = "external", "Link to the brand's own site"

    # Unique slug used in URLs and internal identification.
    slug = models.SlugField(max_length=60, unique=True)

    # Display name shown to customers.
    name = models.CharField(max_length=160)

    # Currency code used for products sold by this brand.
    currency = models.CharField(max_length=3, default="NGN")

    # Whether this brand has an active storefront within the app.
    store_enabled = models.BooleanField(default=False)

    # How purchases are processed: in-app cart or external brand checkout.
    buy_mode = models.CharField(max_length=10, choices=BuyMode.choices, default=BuyMode.EXTERNAL)

    # Brand theme colours stored as JSON for flexibility.
    colours = models.JSONField(default=dict, blank=True)

    # Optional ranking/scoring overrides for products from this brand.
    scoring = models.JSONField(
        default=dict,
        blank=True,
        validators=[validate_scoring],
        help_text="Numbers behind product ranking. Empty uses the built-in defaults.",
    )

    class Meta:
        # Sort brands by their URL-safe slug.
        ordering = ["slug"]

    def __str__(self):
        return self.name
