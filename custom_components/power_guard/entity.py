"""Base entity for Power Guard."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .guard import PowerGuard


class PowerGuardEntity(Entity):
    """Entity backed by a PowerGuard instance."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, guard: PowerGuard, key: str) -> None:
        self.guard = guard
        self._attr_translation_key = key
        self._attr_unique_id = f"{guard.entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, guard.entry.entry_id)},
            name=f"Power Guard {guard.entry.title}",
            manufacturer="VirtualIT",
            model="Power Guard",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, self.guard.signal, self.async_write_ha_state
            )
        )
