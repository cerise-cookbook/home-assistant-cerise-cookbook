"""The Cerise shopping list as a Home Assistant to-do list (also works with voice)."""

from __future__ import annotations

from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntity, TodoListEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import CeriseError
from .coordinator import CeriseConfigEntry
from .entity import CeriseEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: CeriseConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([CeriseShoppingList(entry.runtime_data, "shopping_list")])


class CeriseShoppingList(CeriseEntity, TodoListEntity):
    """Open lines of your (household's) shopping list. Ticking one = bought."""

    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
    )

    @property
    def todo_items(self) -> list[TodoItem]:
        return [
            TodoItem(
                uid=item["id"],
                summary=item["name"],
                description=item.get("amount"),
                status=TodoItemStatus.NEEDS_ACTION,
            )
            for item in self.coordinator.shopping
        ]

    async def async_create_todo_item(self, item: TodoItem) -> None:
        await self._call(self.coordinator.api.add_item(item.summary or ""))

    async def async_update_todo_item(self, item: TodoItem) -> None:
        if item.uid is None:
            return
        await self._call(
            self.coordinator.api.set_item_checked(item.uid, item.status == TodoItemStatus.COMPLETED)
        )

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        for uid in uids:
            await self._call(self.coordinator.api.remove_item(uid), refresh=False)
        await self.coordinator.async_request_refresh()

    async def _call(self, coro, refresh: bool = True) -> None:
        try:
            await coro
        except CeriseError as err:
            raise HomeAssistantError(f"Cerise Cookbook: {err}") from err
        if refresh:
            await self.coordinator.async_request_refresh()
