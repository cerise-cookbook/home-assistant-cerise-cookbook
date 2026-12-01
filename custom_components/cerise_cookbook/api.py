"""Small client for the Cerise Cookbook API (Supabase database functions)."""

from __future__ import annotations

import hashlib
import secrets
from typing import Any

import aiohttp

from .const import SUPABASE_ANON_KEY, SUPABASE_URL


class CeriseError(Exception):
    """Cerise could not be reached or answered with an error."""


class CeriseAuthError(CeriseError):
    """The key is unknown: Home Assistant was disconnected in the app."""


def new_secret() -> str:
    """A new secret key, made and kept by Home Assistant only."""
    return secrets.token_hex(32)


def hash_secret(secret: str) -> str:
    """What Cerise stores and sees during setup: only the SHA-256 of the key."""
    return hashlib.sha256(secret.encode()).hexdigest()


class CeriseApi:
    """Calls the database functions made for Home Assistant."""

    def __init__(self, session: aiohttp.ClientSession, token: str | None = None) -> None:
        self._session = session
        self._token = token

    async def _rpc(self, function: str, params: dict[str, Any]) -> Any:
        try:
            async with self._session.post(
                f"{SUPABASE_URL}/rest/v1/rpc/{function}",
                json=params,
                headers={
                    "apikey": SUPABASE_ANON_KEY,
                    "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
                    "Content-Type": "application/json",
                },
                timeout=aiohttp.ClientTimeout(total=20),
            ) as resp:
                if resp.status == 204:
                    return None
                data = await resp.json(content_type=None)
                if resp.status >= 400:
                    code = data.get("code") if isinstance(data, dict) else None
                    message = data.get("message") if isinstance(data, dict) else str(data)
                    if code == "42501":
                        raise CeriseAuthError(message)
                    raise CeriseError(message or f"HTTP {resp.status}")
                return data
        except (aiohttp.ClientError, TimeoutError) as err:
            raise CeriseError(str(err)) from err

    # Setup ---------------------------------------------------------------

    async def start_pairing(self, token_hash: str, label: str) -> str:
        """Returns the code to show (8 characters)."""
        return await self._rpc(
            "start_home_assistant_pairing", {"p_token_hash": token_hash, "p_label": label}
        )

    async def pairing_done(self, token_hash: str) -> bool:
        return bool(await self._rpc("home_assistant_pairing_done", {"p_token_hash": token_hash}))

    # With the key --------------------------------------------------------

    async def feed(self) -> dict[str, Any]:
        """{"next_up": [...], "shopping": [...], "today": "...", "updated_at": "..."}"""
        return await self._rpc("home_feed", {"p_token": self._token})

    async def add_item(self, name: str) -> str:
        return await self._rpc("home_feed_add_item", {"p_token": self._token, "p_name": name})

    async def set_item_checked(self, item_id: str, checked: bool) -> None:
        await self._rpc(
            "home_feed_set_item_checked",
            {"p_token": self._token, "p_item_id": item_id, "p_checked": checked},
        )

    async def remove_item(self, item_id: str) -> None:
        await self._rpc("home_feed_remove_item", {"p_token": self._token, "p_item_id": item_id})
