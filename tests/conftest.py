"""Shared test setup."""

from datetime import timedelta
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.util import dt as dt_util

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def feed():
    today = dt_util.now().date()
    return {
        "next_up": [
            {"recipe_id": "r1", "title": "Pumpkin curry", "servings": 4, "planned_on": today.isoformat()},
            {"recipe_id": "r2", "title": "Leek soup", "servings": 2, "planned_on": (today + timedelta(days=1)).isoformat()},
            {"recipe_id": "r3", "title": "Lasagne", "servings": 4, "planned_on": None},
            {"recipe_id": "r4", "title": "Old plan", "servings": 4, "planned_on": (today - timedelta(days=2)).isoformat()},
        ],
        "shopping": [
            {"id": "i1", "name": "Milk", "amount": "1 l"},
            {"id": "i2", "name": "Eggs", "amount": None},
        ],
        "today": today.isoformat(),
        "updated_at": "now",
    }


@pytest.fixture
def api(feed):
    """CeriseApi with every network call mocked."""
    with patch("custom_components.cerise_cookbook.CeriseApi", autospec=True) as cls:
        instance = cls.return_value
        instance.feed = AsyncMock(return_value=feed)
        instance.add_item = AsyncMock(return_value="new")
        instance.set_item_checked = AsyncMock()
        instance.remove_item = AsyncMock()
        yield instance
