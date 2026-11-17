from django.contrib import admin

# Register your models here.
from .models import AnswerOption, OptionEffect, Question, Quiz, ResultRule


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 0
    show_change_link = True
    fields = ("position", "code", "text", "type", "sensitive")


class ResultRuleInline(admin.TabularInline):
    model = ResultRule
    extra = 0


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("code", "brand", "kind", "concern", "version", "status")
    list_filter = ("brand", "kind", "status")
    search_fields = ("code",)
    inlines = [QuestionInline, ResultRuleInline]


class AnswerOptionInline(admin.TabularInline):
    model = AnswerOption
    extra = 0
    show_change_link = True
    fields = ("position", "code", "text", "not_sure")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("code", "quiz", "position", "type", "sensitive")
    list_filter = ("quiz", "type", "sensitive")
    search_fields = ("code", "text")
    inlines = [AnswerOptionInline]


class OptionEffectInline(admin.TabularInline):
    model = OptionEffect
    extra = 0


@admin.register(AnswerOption)
class AnswerOptionAdmin(admin.ModelAdmin):
    list_display = ("code", "question", "text", "not_sure")
    list_filter = ("question__quiz",)
    search_fields = ("code", "text")
    inlines = [OptionEffectInline]
