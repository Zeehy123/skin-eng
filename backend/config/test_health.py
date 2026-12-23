import pytest
from rest_framework.test import APIClient


def test_health_is_public():
    response = APIClient().get("/api/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_new_user_defaults_to_editor(django_user_model):
    user = django_user_model.objects.create_user(username="ada", password="x12345678")
    assert user.role == "editor"
