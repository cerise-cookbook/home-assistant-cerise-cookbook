"""Planned recipes as a meals calendar (one all-day event per planned recipe)."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import CeriseConfigEntry
from .entity import CeriseEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: CeriseConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([CeriseMealsCalendar(entry.runtime_data, "meals")])


class CeriseMealsCalendar(CeriseEntity, CalendarEntity):
    def _events(self) -> list[CalendarEvent]:
        events = []
        for recipe in self.coordinator.recipes:
            if not recipe.get("planned_on"):
                continue
            day = date.fromisoformat(recipe["planned_on"])
            servings = recipe.get("servings")
            events.append(
                CalendarEvent(
                    start=day,
                    end=day + timedelta(days=1),
                    summary=recipe["title"],
                    description=f"{servings} servings" if servings else None,
                    uid=f"{recipe.get('recipe_id')}_{day.isoformat()}",
                )
            )
        return sorted(events, key=lambda e: e.start)

    @property
    def event(self) -> CalendarEvent | None:
        """Today's meal, otherwise the next planned one."""
        today = dt_util.now().date()
        return next((e for e in self._events() if e.start >= today), None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        start, end = start_date.date(), end_date.date()
        return [e for e in self._events() if e.end > start and e.start <= end]
