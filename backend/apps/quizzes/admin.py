from django.contrib import admin, messages

from apps.recommender.publishing import QuizInvalid, duplicate_as_draft, publish_quiz

from .models import AnswerOption, OptionEffect, Question, Quiz, ResultRule


class FrozenInlineMixin:
    """An inline is read-only once the quiz it belongs to is no longer a draft."""

    def quiz_of(self, parent):
        return parent

    def _frozen(self, parent):
        quiz = self.quiz_of(parent) if parent is not None else None
        return quiz is not None and not quiz.is_draft

    def has_add_permission(self, request, obj=None):
        return super().has_add_permission(request, obj) and not self._frozen(obj)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and not self._frozen(obj)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and not self._frozen(obj)


class FrozenAdminMixin:
    """A page is read-only once its quiz is no longer a draft."""

    def _frozen(self, obj):
        return obj is not None and not obj.get_quiz().is_draft

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and not self._frozen(obj)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and not self._frozen(obj)


class QuestionInline(FrozenInlineMixin, admin.TabularInline):
    model = Question
    extra = 0
    show_change_link = True
    fields = ("position", "code", "text", "type", "sensitive")


class ResultRuleInline(FrozenInlineMixin, admin.TabularInline):
    model = ResultRule
    extra = 0


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("code", "brand", "kind", "concern", "version", "status")
    list_filter = ("brand", "kind", "status")
    search_fields = ("code",)
    inlines = [QuestionInline, ResultRuleInline]
    actions = ["publish_selected", "duplicate_selected"]

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.is_draft)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and (obj is None or obj.is_draft)

    @admin.action(description="Publish selected drafts (checks every rule first)")
    def publish_selected(self, request, queryset):
        for quiz in queryset:
            try:
                publish_quiz(quiz)
            except QuizInvalid as error:
                self.message_user(
                    request,
                    f"{quiz.code} was not published: " + " | ".join(error.problems),
                    messages.ERROR,
                )
            else:
                self.message_user(request, f"{quiz.code} is now published.", messages.SUCCESS)

    @admin.action(description="Duplicate as a new draft")
    def duplicate_selected(self, request, queryset):
        for quiz in queryset:
            copy = duplicate_as_draft(quiz)
            self.message_user(request, f"Created draft {copy.code}.", messages.SUCCESS)


class AnswerOptionInline(FrozenInlineMixin, admin.TabularInline):
    model = AnswerOption
    extra = 0
    show_change_link = True
    fields = ("position", "code", "text", "not_sure")

    def quiz_of(self, parent):
        return parent.quiz


@admin.register(Question)
class QuestionAdmin(FrozenAdminMixin, admin.ModelAdmin):
    list_display = ("code", "quiz", "position", "type", "sensitive")
    list_filter = ("quiz", "type", "sensitive")
    search_fields = ("code", "text")
    inlines = [AnswerOptionInline]


class OptionEffectInline(FrozenInlineMixin, admin.TabularInline):
    model = OptionEffect
    extra = 0

    def quiz_of(self, parent):
        return parent.question.quiz


@admin.register(AnswerOption)
class AnswerOptionAdmin(FrozenAdminMixin, admin.ModelAdmin):
    list_display = ("code", "question", "text", "not_sure")
    list_filter = ("question__quiz",)
    search_fields = ("code", "text")
    inlines = [OptionEffectInline]
