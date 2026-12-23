"""Swap the fictional demo products for real products from other brands."""

import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.brands.models import Brand
from apps.catalogue.models import Product, ProductIngredient
from apps.knowledge.models import Ingredient, SkinType, StepType


class Command(BaseCommand):
    help = "Replace demo products with seed/real_products.json. Run after load_seed."

    @transaction.atomic
    def handle(self, *args, **options):
        brand = Brand.objects.filter(slug=settings.BRAND_SLUG).first() or Brand.objects.first()
        if brand is None:
            raise CommandError("Run load_seed first.")
        path = settings.BASE_DIR / "seed" / "real_products.json"
        items = json.loads(path.read_text(encoding="utf-8"))["products"]
        shop = path.with_name("shop_products.json")
        if shop.exists():
            seen = {p["buy_url"] for p in items}
            extra = json.loads(shop.read_text(encoding="utf-8"))["products"]
            items += [p for p in extra if p["buy_url"] not in seen]
            codes = [p["code"] for p in items]
            stale = Product.objects.filter(brand=brand, code__startswith="shop-")
            stale.exclude(code__in=codes).delete()
        Product.objects.filter(brand=brand, fictional=True).delete()
        for p in items:
            product, _ = Product.objects.update_or_create(
                brand=brand,
                code=p["code"],
                defaults={
                    "name": p["name"],
                    "step": StepType.objects.get(code=p["step"]),
                    "form": p["form"],
                    "buy_url": p["buy_url"],
                    "image_url": p.get("image_url", ""),
                    "price_kobo": p.get("price_naira", 0) * 100,
                    "fictional": False,
                },
            )
            product.skin_types.set(SkinType.objects.filter(code__in=p["skin_types"]))
            product.product_ingredients.all().delete()
            for position, code in enumerate(p["ingredients"]):
                ProductIngredient.objects.create(
                    product=product,
                    ingredient=Ingredient.objects.get(code=code),
                    position=position,
                )
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(items)} real products."))
