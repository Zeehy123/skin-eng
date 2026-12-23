from django.db import models

from apps.common.validators import validate_scoring


class Brand(models.Model):
    class BuyMode(models.TextChoices):
        CART = "cart", "Own cart and checkout"
        EXTERNAL = "external", "Link to the brand's own site"

    slug = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=160)
    currency = models.CharField(max_length=3, default="NGN")
    store_enabled = models.BooleanField(default=False)
    buy_mode = models.CharField(max_length=10, choices=BuyMode.choices, default=BuyMode.EXTERNAL)
    colours = models.JSONField(default=dict, blank=True)
    scoring = models.JSONField(
        default=dict,
        blank=True,
        validators=[validate_scoring],
        help_text="Numbers behind product ranking. Empty uses the built-in defaults.",
    )

    class Meta:
        ordering = ["slug"]

    def __str__(self):
        return self.name
