"""Global guard on/off switch (maintenance mode)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PowerGuardConfigEntry
from .entity import PowerGuardEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PowerGuardConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([GuardSwitch(entry.runtime_data, "guard")])


class GuardSwitch(PowerGuardEntity, SwitchEntity):
    """Turn the whole guard off, e.g. during maintenance."""

    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool:
        return self.manager.enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.manager.async_set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.manager.async_set_enabled(False)
