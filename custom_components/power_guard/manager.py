"""Manager: owns all guarded switches, storage and notifications."""

from __future__ import annotations

import logging
from collections.abc import Coroutine
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_CALL_SERVICE
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store

from .const import CONF_SWITCHES, SIGNAL_UPDATE, STORAGE_KEY, STORAGE_VERSION
from .guard import SwitchGuard
from .notifier import async_send, build_message

_LOGGER = logging.getLogger(__name__)

OFF_SERVICES = {"turn_off", "toggle"}
OFF_DOMAINS = {"switch", "homeassistant"}


class PowerGuardManager:
    """All guarded switches of the (single) config entry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.options: dict[str, Any] = dict(entry.options)
        self.enabled = True
        self.guards: dict[str, SwitchGuard] = {}
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._unsubs: list[CALLBACK_TYPE] = []

    # ----------------------------------------------------------- lifecycle

    async def async_start(self) -> None:
        stored = await self._store.async_load()
        if stored is None:
            # First start: import the switches chosen in the setup dialog
            stored = {
                "enabled": True,
                "switches": {eid: {} for eid in self.entry.data.get(CONF_SWITCHES, [])},
            }
        self.enabled = stored.get("enabled", True)
        for entity_id, data in stored.get("switches", {}).items():
            self._add(entity_id, data)
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_CALL_SERVICE, self._async_service_called)
        )
        self.async_changed()

    async def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for guard in self.guards.values():
            guard.async_stop()
        await self._store.async_save(self._data())

    async def async_remove_store(self) -> None:
        await self._store.async_remove()

    # ------------------------------------------------------------ switches

    def _add(self, entity_id: str, data: dict[str, Any]) -> SwitchGuard:
        guard = SwitchGuard(self, entity_id, data)
        guard.async_start()
        self.guards[entity_id] = guard
        return guard

    @callback
    def async_add_switch(self, entity_id: str) -> None:
        if entity_id in self.guards:
            raise ValueError(f"{entity_id} is already guarded")
        if not entity_id.startswith("switch."):
            raise ValueError(f"{entity_id} is not a switch")
        self._add(entity_id, {})
        self.async_changed()

    @callback
    def async_remove_switch(self, entity_id: str) -> None:
        guard = self.guards.pop(entity_id)
        guard.async_stop()
        self.async_changed()

    @callback
    def async_set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        if not enabled:
            for guard in self.guards.values():
                guard.async_cancel()
        self.async_changed()

    @callback
    def async_reset(self, entity_id: str | None = None) -> None:
        guards = [self.guards[entity_id]] if entity_id else self.guards.values()
        for guard in guards:
            guard.async_reset()

    # --------------------------------------------------------------- state

    @property
    def problems(self) -> list[SwitchGuard]:
        return [g for g in self.guards.values() if g.problem]

    @property
    def incidents(self) -> int:
        return sum(g.incidents for g in self.guards.values())

    def as_dict(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "options": self.options,
            "entry_id": self.entry.entry_id,
            "switches": sorted(
                (g.as_dict() for g in self.guards.values()),
                key=lambda s: s["name"].lower(),
            ),
        }

    def _data(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "switches": {eid: g.as_storage() for eid, g in self.guards.items()},
        }

    @callback
    def async_changed(self, save: bool = True) -> None:
        if save:
            self._store.async_delay_save(self._data, 5)
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    # --------------------------------------------------------------- tools

    def async_create_task(self, coro: Coroutine[Any, Any, Any], name: str):
        return self.entry.async_create_background_task(
            self.hass, coro, f"power_guard {name}"
        )

    @callback
    def async_notify(self, kind: str, **values: Any) -> None:
        title, message = build_message(self.hass, kind, **values)
        _LOGGER.info("%s", message)
        self.async_create_task(
            async_send(self.hass, self.options, title, message), "notify"
        )

    @callback
    def _async_service_called(self, event: Event) -> None:
        """Remember turn_off/toggle calls aimed at guarded switches."""
        if (
            event.data.get("domain") not in OFF_DOMAINS
            or event.data.get("service") not in OFF_SERVICES
        ):
            return
        data = event.data.get("service_data") or {}
        for guard in self.guards.values():
            if guard.targets(data):
                guard.async_mark_intentional_off()
