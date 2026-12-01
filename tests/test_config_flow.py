"""Setup with a code."""

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cerise_cookbook.api import CeriseError, hash_secret
from custom_components.cerise_cookbook.const import DOMAIN

FLOW_API = "custom_components.cerise_cookbook.config_flow.CeriseApi"


async def _run_flow(hass: HomeAssistant, done: bool, source=config_entries.SOURCE_USER, entry=None):
    with (
        patch(f"{FLOW_API}.start_pairing", AsyncMock(return_value="ABCDEFGH")) as start,
        patch(f"{FLOW_API}.pairing_done", AsyncMock(return_value=done)),
        patch("custom_components.cerise_cookbook.config_flow.PAIRING_POLL_SECONDS", 0),
        patch("custom_components.cerise_cookbook.config_flow.PAIRING_TIMEOUT_SECONDS", 0.05 if not done else 60),
        patch("custom_components.cerise_cookbook.async_setup_entry", AsyncMock(return_value=True)),
    ):
        if entry is None:
            result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": source})
        else:
            result = await entry.start_reauth_flow(hass)
            assert result["step_id"] == "reauth_confirm"
            result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
        assert result["type"] is FlowResultType.SHOW_PROGRESS
        assert result["description_placeholders"]["code"] == "ABCD-EFGH"
        assert result["description_placeholders"]["url"].endswith("/home-assistant?code=ABCDEFGH")
        await hass.async_block_till_done()
        result = await hass.config_entries.flow.async_configure(result["flow_id"])
        token_hash = start.call_args.args[0]
        return result, token_hash


async def test_connect_with_code(hass: HomeAssistant) -> None:
    result, token_hash = await _run_flow(hass, done=True)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Cerise Cookbook"
    # Only the hash was sent; the secret stays in Home Assistant.
    assert hash_secret(result["data"]["token"]) == token_hash
    assert len(result["data"]["token"]) == 64


async def test_code_expires(hass: HomeAssistant) -> None:
    result, _ = await _run_flow(hass, done=False)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "code_expired"


async def test_cannot_connect(hass: HomeAssistant) -> None:
    with patch(f"{FLOW_API}.start_pairing", AsyncMock(side_effect=CeriseError("offline"))):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "cannot_connect"


async def test_reauth_replaces_the_key(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={"token": "old"})
    entry.add_to_hass(hass)
    result, token_hash = await _run_flow(hass, done=True, entry=entry)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert hash_secret(entry.data["token"]) == token_hash
