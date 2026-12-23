from django.urls import path

from .views import MetaView, NextQuestionView, RecommendView

urlpatterns = [
    path("meta/", MetaView.as_view(), name="meta"),
    path("quiz/next/", NextQuestionView.as_view(), name="quiz-next"),
    path("recommend/", RecommendView.as_view(), name="recommend"),
]
