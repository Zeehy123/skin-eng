"""The public API the quiz frontend talks to.

Nothing here stores anything: answers arrive with each request and are forgotten
when the response is sent. That keeps health-related answers out of our database.
"""

from django.conf import settings
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.brands.models import Brand
from skin_engine.engine import recommend
from skin_engine.flow import next_question
from skin_engine.tally import AnswerError

from .snapshot import build_snapshot

DISCLAIMER = (
    "This is a demonstration with sample content. It is guidance, not medical advice. "
    "If you have a severe, painful or changing skin condition, please see a doctor or "
    "dermatologist."
)


class NoBrand(APIException):
    status_code = 503
    default_detail = "No brand is set up yet. Run: python manage.py load_seed"
    default_code = "no_brand"


class QuizRequest(serializers.Serializer):
    answers = serializers.DictField(
        child=serializers.ListField(child=serializers.CharField(), allow_empty=True),
        required=False,
        default=dict,
    )
    concerns = serializers.ListField(
        child=serializers.CharField(), required=False, default=list, max_length=6
    )
    declared_skin_type = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    declared_sensitive = serializers.BooleanField(required=False, default=False)


class PublicView(APIView):
    """No login needed; the throttle in settings limits abuse."""

    permission_classes = [AllowAny]
    authentication_classes = []


def current_snapshot():
    brand = Brand.objects.filter(slug=settings.BRAND_SLUG).first() or Brand.objects.first()
    if brand is None:
        raise NoBrand()
    return brand, build_snapshot(brand)


class MetaView(PublicView):
    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        brand, snapshot = current_snapshot()
        vocab = snapshot.data["vocabularies"]
        return Response(
            {
                "brand": snapshot.data["brand"],
                "skin_types": vocab["skin_types"],
                "step_types": vocab["step_types"],
                "concerns": [
                    {"code": c["code"], "name": c["name"], "summary": c["summary"]}
                    for c in snapshot.concerns.values()
                    if snapshot.concern_quiz(c["code"]) is not None
                ],
                "disclaimer": DISCLAIMER,
            }
        )


class NextQuestionView(PublicView):
    @extend_schema(request=QuizRequest, responses={200: OpenApiTypes.OBJECT})
    def post(self, request):
        data = _valid(request)
        _, snapshot = current_snapshot()
        try:
            return Response(
                next_question(
                    snapshot, data["answers"], data["concerns"], data.get("declared_skin_type")
                )
            )
        except AnswerError as error:
            raise ValidationError({"detail": str(error)}) from error


class RecommendView(PublicView):
    @extend_schema(request=QuizRequest, responses={200: OpenApiTypes.OBJECT})
    def post(self, request):
        data = _valid(request)
        _, snapshot = current_snapshot()
        try:
            result = recommend(
                snapshot,
                data["answers"],
                data["concerns"],
                data.get("declared_skin_type") or None,
                data["declared_sensitive"],
            )
        except AnswerError as error:
            raise ValidationError({"detail": str(error)}) from error
        return Response(_present(result.to_dict(), snapshot))


def _valid(request):
    serializer = QuizRequest(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def _present(data, snapshot):
    """Add the names, links and text a screen needs to the engine's result."""
    skin_types = {t["code"]: t for t in snapshot.data["vocabularies"]["skin_types"]}
    data["skin_type_info"] = skin_types.get(data["skin_type"])
    data["runner_up_name"] = skin_types[data["runner_up"]]["name"] if data["runner_up"] else None
    data["concern_info"] = [
        {
            "code": code,
            "name": snapshot.concerns[code]["name"],
            "band": data["bands"].get(code),
        }
        for code in data["concerns"]
    ]
    for step in data["routine"]:
        for pick in [step["pick"], *step["alternatives"]]:
            if pick:
                pick["buy_url"] = snapshot.products[pick["code"]]["buy_url"]
                pick["image_url"] = snapshot.products[pick["code"]].get("image_url", "")
    data["excluded"] = [
        {"code": code, "name": snapshot.products[code]["name"], "reasons": reasons}
        for code, reasons in data["excluded"].items()
    ]
    data["disclaimer"] = DISCLAIMER
    return data
