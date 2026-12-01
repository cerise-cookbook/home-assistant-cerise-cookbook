"""Reads the Cerise feed every minute, shared by all entities."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import CeriseApi, CeriseAuthError, CeriseError
from .const import DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type CeriseConfigEntry = ConfigEntry[CeriseCoordinator]


class CeriseCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """The feed: recipes to cook (with planned day) and open shopping lines."""

    config_entry: CeriseConfigEntry

    def __init__(self, hass: HomeAssistant, entry: CeriseConfigEntry, api: CeriseApi) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.api.feed()
        except CeriseAuthError as err:
            raise ConfigEntryAuthFailed("Disconnected in the Cerise app") from err
        except CeriseError as err:
            raise UpdateFailed(str(err)) from err

    # Helpers for the entities --------------------------------------------

    @property
    def recipes(self) -> list[dict[str, Any]]:
        return (self.data or {}).get("next_up") or []

    @property
    def shopping(self) -> list[dict[str, Any]]:
        return (self.data or {}).get("shopping") or []

    def planned_for(self, day: date) -> list[dict[str, Any]]:
        return [r for r in self.recipes if r.get("planned_on") == day.isoformat()]

    def options(self, today: date | None = None) -> list[dict[str, Any]]:
        """Recipes you could cook: no day yet, or planned for a past day and not cooked."""
        today = today or dt_util.now().date()
        return [r for r in self.recipes if not r.get("planned_on") or r["planned_on"] < today.isoformat()]

    def tonight(self) -> list[dict[str, Any]]:
        return self.planned_for(dt_util.now().date())

    def tomorrow(self) -> list[dict[str, Any]]:
        return self.planned_for(dt_util.now().date() + timedelta(days=1))
