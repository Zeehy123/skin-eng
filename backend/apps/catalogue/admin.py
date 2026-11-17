from django.contrib import admin

# Register your models here.
from .models import Product, ProductIngredient


class ProductIngredientInline(admin.TabularInline):
    model = ProductIngredient
    extra = 0
    ordering = ("position",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "step", "form", "price_naira", "active", "fictional")
    list_filter = ("brand", "step", "form", "active", "fictional")
    search_fields = ("code", "name")
    filter_horizontal = ("skin_types",)
    inlines = [ProductIngredientInline]

    @admin.display(description="Price (NGN)")
    def price_naira(self, product):
        return f"{product.price_naira:,.2f}"
