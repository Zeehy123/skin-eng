from django.core.validators import (
    MinValueValidator,
)  # Import validator for minimum positive values.
from django.db import models  # Import Django ORM base model classes.

from apps.brands.models import Brand  # Import the Brand model for product ownership.
from apps.knowledge.models import Ingredient, SkinType, StepType

# Import lookup models for ingredients, skin types, and routine step types.
from apps.knowledge.vocab import (
    FORM_CHOICES,
)  # Import allowed product-form choices from the knowledge vocabulary.


class Product(models.Model):  # Define a product model for retail catalog items.
    brand = models.ForeignKey(
        Brand, on_delete=models.CASCADE, related_name="products"
    )  # Link each product to its parent brand.
    code = models.SlugField(
        max_length=80
    )  # Unique-within-brand product identifier used in URLs and references.
    name = models.CharField(max_length=200)  # Human-readable product name shown to customers.
    step = models.ForeignKey(
        StepType, on_delete=models.PROTECT, related_name="products"
    )  # Product step type such as cleanser or moisturizer.
    form = models.CharField(
        max_length=20, choices=FORM_CHOICES
    )  # Product form such as gel, cream, lotion, etc.
    price_kobo = models.PositiveIntegerField(  # Product price stored in kobo to avoid floating-point currency issues.
        validators=[MinValueValidator(1)],
        help_text="Price in kobo (100 kobo = 1 naira).",  # Enforce a minimum price and describe the currency conversion.
    )
    buy_url = models.URLField(blank=True)  # Optional direct purchase URL for the product.
    skin_types = models.ManyToManyField(
        SkinType, related_name="products"
    )  # Skin types this product is relevant to.
    active = models.BooleanField(
        default=True
    )  # Whether the product is currently active and visible.
    fictional = models.BooleanField(
        default=False, help_text="Demo product, not a real item."
    )  # Marks demo-only catalog entries that are not real products.

    class Meta:  # Metadata configuration for the Product model.
        ordering = [
            "brand",
            "step__position",
            "code",
        ]  # Sort products by brand, step order, then code.
        constraints = [  # Add database-level uniqueness rules.
            models.UniqueConstraint(
                fields=["brand", "code"], name="product_code_unique_per_brand"
            )  # Ensure each brand cannot reuse the same product code.
        ]

    def __str__(self):  # Return the product code as the admin/display label.
        return self.code  # Return the product code.

    @property  # Declare a computed property for a user-friendly price.
    def price_naira(self):  # Convert price from kobo to naira.
        return self.price_kobo / 100  # Divide the integer kobo amount by 100 to get naira.


class ProductIngredient(models.Model):  # Store each ingredient listed on a product label.
    """One line of the label. Position 0 is the first ingredient listed."""  # Document that position indicates label order.

    product = models.ForeignKey(  # Link the ingredient line back to the parent product.
        Product,
        on_delete=models.CASCADE,
        related_name="product_ingredients",  # Delete ingredient lines if the product is deleted.
    )
    ingredient = models.ForeignKey(
        Ingredient, on_delete=models.PROTECT, related_name="+"
    )  # Link to the canonical ingredient definition and prevent deleting ingredient records in use.
    position = (
        models.PositiveSmallIntegerField()
    )  # The ingredient's order on the label, starting from 0.

    class Meta:  # Metadata configuration for the product ingredient lines.
        ordering = [
            "product",
            "position",
        ]  # Sort ingredient lines by the product and label position.
        constraints = [  # Define database constraints for label integrity.
            models.UniqueConstraint(
                fields=["product", "position"], name="product_position_unique"
            ),  # Prevent duplicate positions within one product.
            models.UniqueConstraint(  # Prevent the same ingredient from appearing twice on one product.
                fields=["product", "ingredient"],
                name="product_ingredient_unique",  # Enforce uniqueness for product-ingredient pairs.
            ),
        ]

    def __str__(self):  # Return a readable string label for this ingredient entry.
        return f"{self.product.code} #{self.position}: {self.ingredient.code}"  # Show product code, position, and ingredient code in one string.
