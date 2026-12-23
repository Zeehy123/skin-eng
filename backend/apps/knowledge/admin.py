from django.contrib import admin

from .models import (
    AdviceTip,
    CautionGroup,
    CautionRule,
    Concern,
    ConcernIngredient,
    Flag,
    Ingredient,
    RoutineTemplate,
    RoutineTemplateStep,
    SkinType,
    Source,
    StepType,
)


@admin.register(Source)
class SourceAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "publisher", "updated")
    search_fields = ("code", "title", "publisher")


@admin.register(SkinType)
class SkinTypeAdmin(admin.ModelAdmin):
    list_display = ("position", "code", "name")
    list_display_links = ("code",)


@admin.register(Flag)
class FlagAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(StepType)
class StepTypeAdmin(admin.ModelAdmin):
    list_display = ("position", "code", "name")
    list_display_links = ("code",)


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "functions")
    search_fields = ("code", "name")


@admin.register(CautionGroup)
class CautionGroupAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "forms")
    search_fields = ("code", "name")
    filter_horizontal = ("ingredients",)


@admin.register(CautionRule)
class CautionRuleAdmin(admin.ModelAdmin):
    list_display = ("position", "group", "level", "reason", "needs_review")
    list_display_links = ("group",)
    list_filter = ("level", "needs_review", "group")


class ConcernIngredientInline(admin.TabularInline):
    model = ConcernIngredient
    extra = 0
    show_change_link = True
    fields = ("position", "ingredient", "effect", "priority", "needs_review", "source")


@admin.register(Concern)
class ConcernAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "needs_review")
    list_filter = ("needs_review",)
    search_fields = ("code", "name")
    filter_horizontal = ("sources",)
    inlines = [ConcernIngredientInline]


@admin.register(ConcernIngredient)
class ConcernIngredientAdmin(admin.ModelAdmin):
    list_display = ("position", "concern", "effect", "ingredient", "priority", "needs_review")
    list_display_links = ("ingredient",)
    list_filter = ("concern", "effect", "needs_review", "source")
    search_fields = ("ingredient__code", "ingredient__name", "reason")


@admin.register(AdviceTip)
class AdviceTipAdmin(admin.ModelAdmin):
    list_display = ("position", "code", "concern", "needs_review")
    list_display_links = ("code",)
    list_filter = ("concern", "needs_review")
    search_fields = ("code", "text")


class RoutineTemplateStepInline(admin.TabularInline):
    model = RoutineTemplateStep
    extra = 0


@admin.register(RoutineTemplate)
class RoutineTemplateAdmin(admin.ModelAdmin):
    list_display = ("code", "priority", "position", "note")
    inlines = [RoutineTemplateStepInline]
