import json

import pytest
from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command


@pytest.fixture(autouse=True)
def clear_throttle_cache():
    """The API throttle counts requests in the cache; start every test fresh."""
    cache.clear()


@pytest.fixture
def seed():
    return json.loads(settings.SEED_PATH.read_text(encoding="utf-8"))


@pytest.fixture
def seeded(db):
    """The demo seed loaded into the (temporary) database."""
    call_command("load_seed", verbosity=0)
