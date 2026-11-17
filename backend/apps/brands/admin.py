from django.contrib import admin

# Register your models here.
from .models import Brand


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "currency", "store_enabled", "buy_mode")
    prepopulated_fields = {"slug": ("name",)}
