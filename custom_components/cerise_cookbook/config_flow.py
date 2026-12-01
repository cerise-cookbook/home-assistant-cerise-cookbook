"""Connect Cerise Cookbook like signing in on a TV: show a code, approve it in Cerise."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Mapping
from typing import Any

from homeassistant.config_entries import SOURCE_REAUTH, ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import CeriseApi, CeriseError, hash_secret, new_secret
from .const import CONF_TOKEN, CONNECT_URL, DOMAIN, PAIRING_POLL_SECONDS, PAIRING_TIMEOUT_SECONDS

_LOGGER = logging.getLogger(__name__)


class CeriseConfigFlow(ConfigFlow, domain=DOMAIN):
    """Setup: Home Assistant makes a secret key, Cerise gives a code, you approve it."""

    VERSION = 1

    def __init__(self) -> None:
        self._secret: str | None = None
        self._code: str | None = None
        self._wait_task: asyncio.Task[bool] | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Start connecting: get a code and wait until it's approved in Cerise."""
        if self._wait_task is None:
            self._secret = new_secret()
            api = CeriseApi(async_get_clientsession(self.hass))
            label = f"Home Assistant ({self.hass.config.location_name})"[:60]
            try:
                self._code = await api.start_pairing(hash_secret(self._secret), label)
            except CeriseError as err:
                _LOGGER.warning("Could not reach Cerise Cookbook: %s", err)
                return self.async_abort(reason="cannot_connect")
            self._wait_task = self.hass.async_create_task(self._wait_for_approval(api))

        if not self._wait_task.done():
            code = self._code or ""
            return self.async_show_progress(
                step_id="user",
                progress_action="wait_for_approval",
                progress_task=self._wait_task,
                description_placeholders={
                    "code": f"{code[:4]}-{code[4:]}",
                    "url": f"{CONNECT_URL}?code={code}",
                },
            )

        approved = not self._wait_task.cancelled() and self._wait_task.exception() is None and self._wait_task.result()
        return self.async_show_progress_done(next_step_id="finish" if approved else "expired")

    async def _wait_for_approval(self, api: CeriseApi) -> bool:
        token_hash = hash_secret(self._secret or "")
        deadline = time.monotonic() + PAIRING_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            await asyncio.sleep(PAIRING_POLL_SECONDS)
            try:
                if await api.pairing_done(token_hash):
                    return True
            except CeriseError:
                continue  # Network blip: keep waiting.
        return False

    async def async_step_finish(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        data = {CONF_TOKEN: self._secret}
        if self.source == SOURCE_REAUTH:
            return self.async_update_reload_and_abort(self._get_reauth_entry(), data=data)
        return self.async_create_entry(title="Cerise Cookbook", data=data)

    async def async_step_expired(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_abort(reason="code_expired")

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """Disconnected in the app: connect again with a new code."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm")
        return await self.async_step_user()
