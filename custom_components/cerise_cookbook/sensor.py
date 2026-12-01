"""Tonight's dinner and the recipes to cook, for dashboards, automations and briefings."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import CeriseConfigEntry
from .entity import CeriseEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: CeriseConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([TonightSensor(coordinator, "tonight"), ToCookSensor(coordinator, "to_cook")])


def _titles(recipes: list[dict[str, Any]]) -> list[str]:
    return [r["title"] for r in recipes]


class TonightSensor(CeriseEntity, SensorEntity):
    """The recipe planned for today (empty when nothing is planned).

    Attributes: tonight, tomorrow and options (recipes without a day, or planned
    for a past day and not cooked yet), so a briefing can suggest something.
    """

    _attr_icon = "mdi:silverware-fork-knife"

    @property
    def native_value(self) -> str | None:
        titles = _titles(self.coordinator.tonight())
        return " · ".join(titles)[:255] if titles else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "tonight": _titles(self.coordinator.tonight()),
            "tomorrow": _titles(self.coordinator.tomorrow()),
            "options": _titles(self.coordinator.options()),
        }


class ToCookSensor(CeriseEntity, SensorEntity):
    """How many recipes are waiting "to cook", with the list (planned day first)."""

    _attr_icon = "mdi:chef-hat"
    _attr_native_unit_of_measurement = "recipes"

    @property
    def native_value(self) -> int:
        return len(self.coordinator.recipes)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "recipes": [
                {"title": r["title"], "planned_on": r.get("planned_on"), "servings": r.get("servings")}
                for r in self.coordinator.recipes
            ]
        }
