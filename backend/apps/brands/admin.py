from django.contrib import admin

from .models import Brand


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "currency", "store_enabled", "buy_mode")
    prepopulated_fields = {"slug": ("name",)}
