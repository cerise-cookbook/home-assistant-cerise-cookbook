"""Setup with a code: approve in Cerise, then Submit."""

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cerise_cookbook.api import CeriseError, hash_secret
from custom_components.cerise_cookbook.const import DOMAIN

FLOW_API = "custom_components.cerise_cookbook.config_flow.CeriseApi"


def _patches(done):
    return (
        patch(f"{FLOW_API}.start_pairing", AsyncMock(return_value="ABCDEFGH")),
        patch(f"{FLOW_API}.pairing_done", AsyncMock(side_effect=done)),
        patch("custom_components.cerise_cookbook.async_setup_entry", AsyncMock(return_value=True)),
    )


async def test_connect_with_code(hass: HomeAssistant) -> None:
    p1, p2, p3 = _patches([False, True])
    with p1 as start, p2, p3:
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "approve"
        assert result["description_placeholders"]["code"] == "ABCD-EFGH"
        assert result["description_placeholders"]["url"].endswith("/home-assistant?code=ABCDEFGH")

        # Submit before tapping Connect in Cerise: says so, stays on the form.
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "not_approved"}

        # Approved, Submit again: done.
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
        token_hash = start.call_args.args[0]
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Cerise Cookbook"
    # Only the hash was sent; the secret stays in Home Assistant.
    assert hash_secret(result["data"]["token"]) == token_hash
    assert len(result["data"]["token"]) == 64


async def test_cannot_connect(hass: HomeAssistant) -> None:
    with patch(f"{FLOW_API}.start_pairing", AsyncMock(side_effect=CeriseError("offline"))):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "cannot_connect"


async def test_offline_when_submitting(hass: HomeAssistant) -> None:
    p1, p2, p3 = _patches(CeriseError("offline"))
    with p1, p2, p3:
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {"base": "cannot_connect"}


async def test_reauth_replaces_the_key(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={"token": "old"})
    entry.add_to_hass(hass)
    p1, p2, p3 = _patches([True])
    with p1 as start, p2, p3:
        result = await entry.start_reauth_flow(hass)
        assert result["step_id"] == "reauth_confirm"
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
        assert result["step_id"] == "approve"
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
        token_hash = start.call_args.args[0]
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert hash_secret(entry.data["token"]) == token_hash
