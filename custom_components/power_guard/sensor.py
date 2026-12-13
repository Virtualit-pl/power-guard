"""Incident counter for Power Guard."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PowerGuardConfigEntry
from .entity import PowerGuardEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PowerGuardConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([IncidentsSensor(entry.runtime_data, "incidents")])


class IncidentsSensor(PowerGuardEntity, SensorEntity):
    """Total number of incidents of all guarded switches."""

    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self) -> int:
        return self.manager.incidents

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "guarded": len(self.manager.guards),
            "per_switch": {
                g.entity_id: g.incidents for g in self.manager.guards.values()
            },
        }
