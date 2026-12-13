"""Sensors for Power Guard."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PowerGuardConfigEntry
from .const import EVENT_KINDS
from .entity import PowerGuardEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PowerGuardConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    guard = entry.runtime_data
    async_add_entities(
        [
            IncidentsSensor(guard, "incidents"),
            LastEventSensor(guard, "last_event"),
            LastEventTimeSensor(guard, "last_event_time"),
        ]
    )


class IncidentsSensor(PowerGuardEntity, SensorEntity):
    """Number of incidents (unexpected switch-offs and unavailability)."""

    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    @property
    def native_value(self) -> int:
        return self.guard.incidents


class LastEventSensor(PowerGuardEntity, SensorEntity):
    """What happened last."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = EVENT_KINDS

    @property
    def native_value(self) -> str | None:
        return self.guard.last_event

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "attempts": self.guard.last_attempts,
            "guarded_entity": self.guard.entity_id,
        }


class LastEventTimeSensor(PowerGuardEntity, SensorEntity):
    """When it happened."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self) -> datetime | None:
        return self.guard.last_event_time
