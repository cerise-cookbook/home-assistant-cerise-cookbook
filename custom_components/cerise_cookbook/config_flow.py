"""Connect Cerise Cookbook like signing in on a TV: show a code, approve it in Cerise.

A plain form (not a progress spinner): on a phone you leave the Home Assistant
app to approve in the browser, and a spinner could miss the moment you did.
You come back and tap Submit; if it isn't approved yet, the form says so.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from homeassistant.config_entries import SOURCE_REAUTH, ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import CeriseApi, CeriseError, hash_secret, new_secret
from .const import CONF_TOKEN, CONNECT_URL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class CeriseConfigFlow(ConfigFlow, domain=DOMAIN):
    """Setup: Home Assistant makes a secret key, Cerise gives a code, you approve it."""

    VERSION = 1

    def __init__(self) -> None:
        self._secret: str | None = None
        self._code: str | None = None

    def _api(self) -> CeriseApi:
        return CeriseApi(async_get_clientsession(self.hass))

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Get a code, then show it with the link."""
        self._secret = new_secret()
        label = f"Home Assistant ({self.hass.config.location_name})"[:60]
        try:
            self._code = await self._api().start_pairing(hash_secret(self._secret), label)
        except CeriseError as err:
            _LOGGER.warning("Could not reach Cerise Cookbook: %s", err)
            return self.async_abort(reason="cannot_connect")
        return await self.async_step_approve()

    async def async_step_approve(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Shows the link and code; Submit checks that you tapped Connect in Cerise."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                approved = await self._api().pairing_done(hash_secret(self._secret or ""))
            except CeriseError:
                errors["base"] = "cannot_connect"
            else:
                if approved:
                    return await self.async_step_finish()
                errors["base"] = "not_approved"
        code = self._code or ""
        return self.async_show_form(
            step_id="approve",
            errors=errors,
            description_placeholders={
                "code": f"{code[:4]}-{code[4:]}",
                "url": f"{CONNECT_URL}?code={code}",
            },
        )

    async def async_step_finish(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        data = {CONF_TOKEN: self._secret}
        if self.source == SOURCE_REAUTH:
            return self.async_update_reload_and_abort(self._get_reauth_entry(), data=data)
        return self.async_create_entry(title="Cerise Cookbook", data=data)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """Disconnected in the app: connect again with a new code."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm")
        return await self.async_step_user()
