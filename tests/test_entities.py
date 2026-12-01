"""Entities made from the feed."""

from homeassistant.components.todo import DOMAIN as TODO_DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cerise_cookbook.api import CeriseAuthError
from custom_components.cerise_cookbook.const import DOMAIN

TODO = "todo.cerise_cookbook_shopping_list"
TONIGHT = "sensor.cerise_cookbook_tonight_s_dinner"
TO_COOK = "sensor.cerise_cookbook_recipes_to_cook"
MEALS = "calendar.cerise_cookbook_meals"


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, data={"token": "secret"})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_entities(hass: HomeAssistant, api) -> None:
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.LOADED

    assert hass.states.get(TODO).state == "2"

    tonight = hass.states.get(TONIGHT)
    assert tonight.state == "Pumpkin curry"
    assert tonight.attributes["tomorrow"] == ["Leek soup"]
    # No day yet, or a past day not cooked: options. Tomorrow's is not an option.
    assert tonight.attributes["options"] == ["Lasagne", "Old plan"]

    assert hass.states.get(TO_COOK).state == "4"

    meals = hass.states.get(MEALS)
    assert meals.attributes["message"] == "Pumpkin curry"
    assert meals.state == "on"


async def test_nothing_planned_tonight(hass: HomeAssistant, api, feed) -> None:
    feed["next_up"] = [r for r in feed["next_up"] if r["recipe_id"] != "r1"]
    await _setup(hass)
    assert hass.states.get(TONIGHT).state == "unknown"
    assert hass.states.get(TONIGHT).attributes["options"] == ["Lasagne", "Old plan"]


async def test_shopping_list_actions(hass: HomeAssistant, api) -> None:
    await _setup(hass)

    items = await hass.services.async_call(
        TODO_DOMAIN, "get_items", {}, target={"entity_id": TODO}, blocking=True, return_response=True
    )
    assert [i["summary"] for i in items[TODO]["items"]] == ["Milk", "Eggs"]
    assert items[TODO]["items"][0]["description"] == "1 l"

    await hass.services.async_call(TODO_DOMAIN, "add_item", {"item": "Bread"}, target={"entity_id": TODO}, blocking=True)
    api.add_item.assert_awaited_once_with("Bread")

    await hass.services.async_call(
        TODO_DOMAIN, "update_item", {"item": "Milk", "status": "completed"}, target={"entity_id": TODO}, blocking=True
    )
    api.set_item_checked.assert_awaited_once_with("i1", True)

    await hass.services.async_call(TODO_DOMAIN, "remove_item", {"item": ["Eggs"]}, target={"entity_id": TODO}, blocking=True)
    api.remove_item.assert_awaited_once_with("i2")


async def test_disconnected_in_app_asks_to_connect_again(hass: HomeAssistant, api) -> None:
    api.feed.side_effect = CeriseAuthError("Unknown token.")
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert any(f["context"]["source"] == "reauth" for f in flows)
