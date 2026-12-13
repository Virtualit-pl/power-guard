"""Reset button for Power Guard."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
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
    async_add_entities([ResetButton(entry.runtime_data, "reset")])


class ResetButton(PowerGuardEntity, ButtonEntity):
    """Reset the statistics and the problem flag."""

    _attr_entity_category = EntityCategory.CONFIG

    async def async_press(self) -> None:
        self.guard.async_reset()
