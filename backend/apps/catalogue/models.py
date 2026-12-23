from django.db import models

from apps.brands.models import Brand
from apps.knowledge.models import Ingredient, SkinType, StepType
from apps.knowledge.vocab import FORM_CHOICES


class Product(models.Model):
    brand = models.ForeignKey(Brand, on_delete=models.CASCADE, related_name="products")
    code = models.SlugField(max_length=80)
    name = models.CharField(max_length=200)
    step = models.ForeignKey(StepType, on_delete=models.PROTECT, related_name="products")
    form = models.CharField(max_length=20, choices=FORM_CHOICES)
    price_kobo = models.PositiveIntegerField(
        default=0, blank=True, help_text="Price in kobo (100 kobo = 1 naira). 0 hides the price."
    )
    buy_url = models.URLField(blank=True)
    image_url = models.URLField(blank=True)
    skin_types = models.ManyToManyField(SkinType, related_name="products")
    active = models.BooleanField(default=True)
    fictional = models.BooleanField(default=False, help_text="Demo product, not a real item.")

    class Meta:
        ordering = ["brand", "step__position", "code"]
        constraints = [
            models.UniqueConstraint(fields=["brand", "code"], name="product_code_unique_per_brand")
        ]

    def __str__(self):
        return self.code

    @property
    def price_naira(self):
        return self.price_kobo / 100


class ProductIngredient(models.Model):
    """One line of the label. Position 0 is the first ingredient listed."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="product_ingredients"
    )
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT, related_name="+")
    position = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["product", "position"]
        constraints = [
            models.UniqueConstraint(fields=["product", "position"], name="product_position_unique"),
            models.UniqueConstraint(
                fields=["product", "ingredient"], name="product_ingredient_unique"
            ),
        ]

    def __str__(self):
        return f"{self.product.code} #{self.position}: {self.ingredient.code}"
