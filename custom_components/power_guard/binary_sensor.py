"""Problem binary sensor for Power Guard."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PowerGuardConfigEntry
from .entity import PowerGuardEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PowerGuardConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([ProblemBinarySensor(entry.runtime_data, "problem")])


class ProblemBinarySensor(PowerGuardEntity, BinarySensorEntity):
    """On while any guarded switch has an unresolved problem."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self) -> bool:
        return bool(self.manager.problems)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        problems = self.manager.problems
        return {
            "switches": [g.entity_id for g in problems],
            "names": [g.name for g in problems],
        }
