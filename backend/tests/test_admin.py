import pytest
from django.apps import apps as django_apps
from django.contrib import admin
from django.core.management import call_command
from django.urls import reverse

OUR_APPS = {"brands", "knowledge", "catalogue", "quizzes"}


def our_models():
    return [m for m in admin.site._registry if m._meta.app_label in OUR_APPS]


def test_every_model_can_be_edited_in_the_admin():
    """Each model is either registered itself or shown as an inline of one that is."""
    editable = set(our_models())
    for model_admin in admin.site._registry.values():
        editable |= {inline.model for inline in model_admin.inlines}
    for app in OUR_APPS:
        for model in django_apps.get_app_config(app).get_models():
            assert model in editable, f"{model.__name__} cannot be edited in the admin"


@pytest.mark.django_db
def test_every_admin_list_and_add_page_loads(admin_client):
    for model in our_models():
        label, name = model._meta.app_label, model._meta.model_name
        for page in ("changelist", "add"):
            response = admin_client.get(reverse(f"admin:{label}_{name}_{page}"))
            assert response.status_code == 200, (model.__name__, page)


@pytest.mark.django_db
def test_every_change_page_loads_with_real_data(admin_client, seeded):
    for model in our_models():
        label, name = model._meta.app_label, model._meta.model_name
        obj = model.objects.first()
        if obj is None:
            continue
        response = admin_client.get(reverse(f"admin:{label}_{name}_change", args=[obj.pk]))
        assert response.status_code == 200, model.__name__


@pytest.mark.django_db
def test_migrations_are_up_to_date():
    # Fails if a model was changed without running makemigrations.
    call_command("makemigrations", "--check", "--dry-run")
