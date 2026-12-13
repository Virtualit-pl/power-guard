"""The guard: watches one switch and keeps it on."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_ENTITY_ID,
    EVENT_CALL_SERVICE,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Context,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_IGNORE_MANUAL_OFF,
    CONF_MAX_ATTEMPTS,
    CONF_RETRY_DELAY,
    CONF_SWITCH_ENTITY,
    CONF_UNAVAILABLE_TIMEOUT,
    CONFIRM_TIMEOUT,
    DOMAIN,
    EVENT_BACK_ONLINE,
    EVENT_FAILED,
    EVENT_OFF_NO_RETRY,
    EVENT_RESTORED,
    EVENT_UNAVAILABLE,
    INTENTIONAL_OFF_WINDOW,
    MAX_RETRY_DELAY,
    STORAGE_VERSION,
)
from .notifier import async_send, build_message

_LOGGER = logging.getLogger(__name__)

OFF_SERVICES = {"turn_off", "toggle"}
OFF_DOMAINS = {"switch", "homeassistant"}


async def _sleep(seconds: float) -> None:
    """Sleep; separate function so tests can skip the waiting."""
    await asyncio.sleep(seconds)


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",")]
    return list(value)


class PowerGuard:
    """Guard for one switch entity."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.entity_id: str = entry.data[CONF_SWITCH_ENTITY]
        self.options: dict[str, Any] = dict(entry.options)
        self.signal = f"{DOMAIN}_{entry.entry_id}_update"
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )

        # Persistent state
        self.enabled = True
        self.incidents = 0
        self.last_event: str | None = None
        self.last_event_time: datetime | None = None
        self.last_attempts = 0
        self.problem = False

        # Runtime state
        self._last_known: str | None = None  # last "on"/"off" seen
        self._intentional_off_until: datetime | None = None
        self._retry_task: asyncio.Task[None] | None = None
        self._unavailable_unsub: CALLBACK_TYPE | None = None
        self._unavailable_reported = False
        self._unsubs: list[CALLBACK_TYPE] = []

    # ------------------------------------------------------------------ setup

    async def async_start(self) -> None:
        """Load stored state and start listening."""
        if stored := await self._store.async_load():
            self.enabled = stored.get("enabled", True)
            self.incidents = stored.get("incidents", 0)
            self.last_event = stored.get("last_event")
            if raw := stored.get("last_event_time"):
                self.last_event_time = dt_util.parse_datetime(raw)
            self.last_attempts = stored.get("last_attempts", 0)
            self.problem = stored.get("problem", False)

        if (state := self.hass.states.get(self.entity_id)) and state.state in (
            STATE_ON,
            STATE_OFF,
        ):
            self._last_known = state.state

        self._unsubs.append(
            async_track_state_change_event(
                self.hass, [self.entity_id], self._async_state_changed
            )
        )
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_CALL_SERVICE, self._async_service_called)
        )

    async def async_stop(self) -> None:
        """Stop listening and save state."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        self._cancel_unavailable_timer()
        self._cancel_retry()
        await self._store.async_save(self._data())

    async def async_remove_store(self) -> None:
        """Delete stored state (entry removed)."""
        await self._store.async_remove()

    # --------------------------------------------------------------- controls

    @property
    def name(self) -> str:
        if state := self.hass.states.get(self.entity_id):
            return state.name
        return self.entry.title

    @property
    def retrying(self) -> bool:
        return self._retry_task is not None and not self._retry_task.done()

    @callback
    def async_set_enabled(self, enabled: bool) -> None:
        """Turn the guard on or off."""
        self.enabled = enabled
        if not enabled:
            self._cancel_retry()
            self._cancel_unavailable_timer()
        self._changed()

    @callback
    def async_reset(self) -> None:
        """Reset statistics and the problem flag."""
        self.incidents = 0
        self.last_event = None
        self.last_event_time = None
        self.last_attempts = 0
        self.problem = False
        self._changed()

    # ------------------------------------------------------------- listeners

    @callback
    def _async_service_called(self, event: Event) -> None:
        """Remember turn_off/toggle calls aimed at our switch."""
        if (
            event.data.get("domain") not in OFF_DOMAINS
            or event.data.get("service") not in OFF_SERVICES
        ):
            return
        if not self._targets_me(event.data.get("service_data") or {}):
            return
        self._intentional_off_until = dt_util.utcnow() + timedelta(
            seconds=INTENTIONAL_OFF_WINDOW
        )
        if self.options[CONF_IGNORE_MANUAL_OFF]:
            self._cancel_retry()

    def _targets_me(self, data: dict[str, Any]) -> bool:
        """Check whether service data targets our entity."""
        if ATTR_ENTITY_ID in data:
            ids = _as_list(data[ATTR_ENTITY_ID])
            return self.entity_id in ids or "all" in ids

        entity = er.async_get(self.hass).async_get(self.entity_id)
        if entity is None:
            return False
        if entity.device_id and entity.device_id in _as_list(data.get("device_id")):
            return True
        area_id = entity.area_id
        if not area_id and entity.device_id:
            device = dr.async_get(self.hass).async_get(entity.device_id)
            area_id = device.area_id if device else None
        if area_id and area_id in _as_list(data.get("area_id")):
            return True
        return bool(set(entity.labels) & set(_as_list(data.get("label_id"))))

    @callback
    def _async_state_changed(self, event: Event[EventStateChangedData]) -> None:
        new: State | None = event.data["new_state"]
        old: State | None = event.data["old_state"]
        if new is None or self.hass.is_stopping or not self.enabled:
            if new is not None and new.state in (STATE_ON, STATE_OFF):
                self._last_known = new.state
            return

        if new.state == STATE_UNAVAILABLE:
            if old is None or old.state != STATE_UNAVAILABLE:
                self._start_unavailable_timer()
            return

        self._cancel_unavailable_timer()
        was_reported = self._unavailable_reported
        self._unavailable_reported = False

        if new.state == STATE_ON:
            self._last_known = STATE_ON
            if was_reported:
                self._record(EVENT_BACK_ONLINE, count=False)
                self._notify(EVENT_BACK_ONLINE)
            if not self.retrying and self.problem:
                self.problem = False
                self._changed()
            return

        if new.state != STATE_OFF:
            return  # unknown etc.

        was_on = self._last_known == STATE_ON
        self._last_known = STATE_OFF
        if not was_on:
            if was_reported:
                self._record(EVENT_BACK_ONLINE, count=False)
                self._notify(EVENT_BACK_ONLINE)
            return
        if self._is_intentional(new):
            _LOGGER.debug("%s turned off on purpose", self.entity_id)
            if was_reported:
                self._record(EVENT_BACK_ONLINE, count=False)
                self._notify(EVENT_BACK_ONLINE)
            return
        self._handle_unexpected_off()

    def _is_intentional(self, state: State) -> bool:
        if not self.options[CONF_IGNORE_MANUAL_OFF]:
            return False
        if state.context.user_id is not None:
            return True
        return (
            self._intentional_off_until is not None
            and dt_util.utcnow() <= self._intentional_off_until
        )

    # ------------------------------------------------------------ unexpected

    def _handle_unexpected_off(self) -> None:
        _LOGGER.info("%s switched off unexpectedly", self.entity_id)
        self.incidents += 1
        self.problem = True
        if self.options[CONF_MAX_ATTEMPTS] <= 0:
            self._record(EVENT_OFF_NO_RETRY, count=False)
            self._notify(EVENT_OFF_NO_RETRY)
            return
        self._changed()
        if not self.retrying:
            self._retry_task = self.entry.async_create_background_task(
                self.hass, self._async_retry(), f"{DOMAIN} retry {self.entity_id}"
            )

    async def _async_retry(self) -> None:
        delay = float(self.options[CONF_RETRY_DELAY])
        max_attempts = int(self.options[CONF_MAX_ATTEMPTS])
        for attempt in range(1, max_attempts + 1):
            await _sleep(delay)
            if self._is_on():
                self._finish(True, attempt - 1)
                return
            _LOGGER.debug("%s: turn-on attempt %s", self.entity_id, attempt)
            try:
                await self.hass.services.async_call(
                    "switch",
                    "turn_on",
                    {ATTR_ENTITY_ID: self.entity_id},
                    blocking=True,
                    context=Context(),
                )
            except (HomeAssistantError, ValueError) as err:
                _LOGGER.warning("%s: turn_on failed: %s", self.entity_id, err)
            if await self._async_wait_for_on(CONFIRM_TIMEOUT):
                self._finish(True, attempt)
                return
            delay = min(delay * 2, MAX_RETRY_DELAY)
        self._finish(False, max_attempts)

    async def _async_wait_for_on(self, timeout: int) -> bool:
        for _ in range(timeout):
            if self._is_on():
                return True
            await _sleep(1)
        return self._is_on()

    def _is_on(self) -> bool:
        state = self.hass.states.get(self.entity_id)
        return state is not None and state.state == STATE_ON

    def _finish(self, success: bool, attempts: int) -> None:
        self.problem = not success
        kind = EVENT_RESTORED if success else EVENT_FAILED
        self._record(kind, attempts=attempts, count=False)
        self._notify(kind, attempts=max(attempts, 1))

    # ----------------------------------------------------------- unavailable

    def _start_unavailable_timer(self) -> None:
        self._cancel_unavailable_timer()
        self._unavailable_unsub = async_call_later(
            self.hass,
            self.options[CONF_UNAVAILABLE_TIMEOUT],
            self._async_unavailable_timeout,
        )

    def _cancel_unavailable_timer(self) -> None:
        if self._unavailable_unsub:
            self._unavailable_unsub()
            self._unavailable_unsub = None

    @callback
    def _async_unavailable_timeout(self, _now: datetime) -> None:
        self._unavailable_unsub = None
        if not self.enabled:
            return
        self._unavailable_reported = True
        self.incidents += 1
        self.problem = True
        self._record(EVENT_UNAVAILABLE, count=False)
        self._notify(EVENT_UNAVAILABLE, seconds=self.options[CONF_UNAVAILABLE_TIMEOUT])

    # --------------------------------------------------------------- helpers

    def _cancel_retry(self) -> None:
        if self.retrying:
            assert self._retry_task
            self._retry_task.cancel()
        self._retry_task = None

    def _record(self, kind: str, attempts: int = 0, count: bool = True) -> None:
        if count:
            self.incidents += 1
        self.last_event = kind
        self.last_event_time = dt_util.utcnow()
        self.last_attempts = attempts
        self._changed()

    def _notify(self, kind: str, **values: Any) -> None:
        title, message = build_message(self.hass, kind, name=self.name, **values)
        _LOGGER.info("%s", message)
        self.entry.async_create_background_task(
            self.hass,
            async_send(self.hass, self.options, title, message),
            f"{DOMAIN} notify {self.entity_id}",
        )

    def _changed(self) -> None:
        self._store.async_delay_save(self._data, 5)
        async_dispatcher_send(self.hass, self.signal)

    def _data(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "incidents": self.incidents,
            "last_event": self.last_event,
            "last_event_time": (
                self.last_event_time.isoformat() if self.last_event_time else None
            ),
            "last_attempts": self.last_attempts,
            "problem": self.problem,
        }
