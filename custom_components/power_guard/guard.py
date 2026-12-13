"""Guard logic for one switch."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import (
    CALLBACK_TYPE,
    Context,
    Event,
    EventStateChangedData,
    State,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    CONF_IGNORE_MANUAL_OFF,
    CONF_MAX_ATTEMPTS,
    CONF_RETRY_DELAY,
    CONF_UNAVAILABLE_TIMEOUT,
    CONFIRM_TIMEOUT,
    EVENT_BACK_ONLINE,
    EVENT_FAILED,
    EVENT_OFF_NO_RETRY,
    EVENT_RESTORED,
    EVENT_UNAVAILABLE,
    INTENTIONAL_OFF_WINDOW,
    MAX_RETRY_DELAY,
)

if TYPE_CHECKING:
    from .manager import PowerGuardManager

_LOGGER = logging.getLogger(__name__)


async def _sleep(seconds: float) -> None:
    """Sleep; separate function so tests can skip the waiting."""
    await asyncio.sleep(seconds)


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",")]
    return list(value)


class SwitchGuard:
    """Keeps one switch on."""

    def __init__(
        self, manager: PowerGuardManager, entity_id: str, stored: dict[str, Any]
    ) -> None:
        self.manager = manager
        self.hass = manager.hass
        self.entity_id = entity_id

        self.enabled: bool = stored.get("enabled", True)
        self.incidents: int = stored.get("incidents", 0)
        self.last_event: str | None = stored.get("last_event")
        self.last_event_time: datetime | None = (
            dt_util.parse_datetime(stored["last_event_time"])
            if stored.get("last_event_time")
            else None
        )
        self.last_attempts: int = stored.get("last_attempts", 0)
        self.problem: bool = stored.get("problem", False)

        self._last_known: str | None = None
        self._intentional_off_until: datetime | None = None
        self._retry_task: asyncio.Task[None] | None = None
        self._unavailable_unsub: CALLBACK_TYPE | None = None
        self._unavailable_reported = False
        self._unsub_state: CALLBACK_TYPE | None = None

    # ----------------------------------------------------------- lifecycle

    @callback
    def async_start(self) -> None:
        if (state := self.hass.states.get(self.entity_id)) and state.state in (
            STATE_ON,
            STATE_OFF,
        ):
            self._last_known = state.state
        self._unsub_state = async_track_state_change_event(
            self.hass, [self.entity_id], self._async_state_changed
        )

    @callback
    def async_stop(self) -> None:
        if self._unsub_state:
            self._unsub_state()
            self._unsub_state = None
        self.async_cancel()

    @callback
    def async_cancel(self) -> None:
        """Cancel a running retry and the unavailability timer."""
        self._cancel_unavailable_timer()
        if self.retrying:
            assert self._retry_task
            self._retry_task.cancel()
        self._retry_task = None

    # ------------------------------------------------------------- queries

    @property
    def active(self) -> bool:
        return self.enabled and self.manager.enabled

    @property
    def retrying(self) -> bool:
        return self._retry_task is not None and not self._retry_task.done()

    @property
    def name(self) -> str:
        if state := self.hass.states.get(self.entity_id):
            return state.name
        if entry := er.async_get(self.hass).async_get(self.entity_id):
            return entry.name or entry.original_name or self.entity_id
        return self.entity_id

    def as_storage(self) -> dict[str, Any]:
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

    def as_dict(self) -> dict[str, Any]:
        return {
            "entity_id": self.entity_id,
            "name": self.name,
            "retrying": self.retrying,
            **self.as_storage(),
        }

    # ------------------------------------------------------------ controls

    @callback
    def async_set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        if not enabled:
            self.async_cancel()
        self.manager.async_changed()

    @callback
    def async_reset(self) -> None:
        self.incidents = 0
        self.last_event = None
        self.last_event_time = None
        self.last_attempts = 0
        self.problem = False
        self.manager.async_changed()

    # --------------------------------------------- intentional switch-offs

    def targets(self, data: dict[str, Any]) -> bool:
        """Check whether service data targets this switch."""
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
    def async_mark_intentional_off(self) -> None:
        self._intentional_off_until = dt_util.utcnow() + timedelta(
            seconds=INTENTIONAL_OFF_WINDOW
        )
        if self.manager.options[CONF_IGNORE_MANUAL_OFF] and self.retrying:
            self.async_cancel()
            self.manager.async_changed()

    def _is_intentional(self, state: State) -> bool:
        if not self.manager.options[CONF_IGNORE_MANUAL_OFF]:
            return False
        if state.context.user_id is not None:
            return True
        return (
            self._intentional_off_until is not None
            and dt_util.utcnow() <= self._intentional_off_until
        )

    # ------------------------------------------------------- state changes

    @callback
    def _async_state_changed(self, event: Event[EventStateChangedData]) -> None:
        new: State | None = event.data["new_state"]
        old: State | None = event.data["old_state"]
        if new is None or self.hass.is_stopping or not self.active:
            if new is not None and new.state in (STATE_ON, STATE_OFF):
                self._last_known = new.state
            self.manager.async_changed(save=False)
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
                self._event(EVENT_BACK_ONLINE)
            elif not self.retrying and self.problem:
                self.problem = False
                self.manager.async_changed()
            else:
                self.manager.async_changed(save=False)
            return

        if new.state != STATE_OFF:
            return

        was_on = self._last_known == STATE_ON
        self._last_known = STATE_OFF
        if not was_on or self._is_intentional(new):
            if was_reported:
                self._event(EVENT_BACK_ONLINE)
            else:
                self.manager.async_changed(save=False)
            return
        self._handle_unexpected_off()

    def _handle_unexpected_off(self) -> None:
        _LOGGER.info("%s switched off unexpectedly", self.entity_id)
        self.incidents += 1
        self.problem = True
        if self.manager.options[CONF_MAX_ATTEMPTS] <= 0:
            self._event(EVENT_OFF_NO_RETRY)
            return
        if not self.retrying:
            self._retry_task = self.manager.async_create_task(
                self._async_retry(), f"retry {self.entity_id}"
            )
        self.manager.async_changed()

    async def _async_retry(self) -> None:
        delay = float(self.manager.options[CONF_RETRY_DELAY])
        max_attempts = int(self.manager.options[CONF_MAX_ATTEMPTS])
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
        self._retry_task = None
        self.problem = not success
        self._event(
            EVENT_RESTORED if success else EVENT_FAILED, attempts=max(attempts, 1)
        )

    # --------------------------------------------------------- unavailable

    def _start_unavailable_timer(self) -> None:
        self._cancel_unavailable_timer()
        self._unavailable_unsub = async_call_later(
            self.hass,
            self.manager.options[CONF_UNAVAILABLE_TIMEOUT],
            self._async_unavailable_timeout,
        )
        self.manager.async_changed(save=False)

    def _cancel_unavailable_timer(self) -> None:
        if self._unavailable_unsub:
            self._unavailable_unsub()
            self._unavailable_unsub = None

    @callback
    def _async_unavailable_timeout(self, _now: datetime) -> None:
        self._unavailable_unsub = None
        if not self.active:
            return
        self._unavailable_reported = True
        self.incidents += 1
        self.problem = True
        self._event(
            EVENT_UNAVAILABLE, seconds=self.manager.options[CONF_UNAVAILABLE_TIMEOUT]
        )

    # -------------------------------------------------------------- helper

    def _event(self, kind: str, **values: Any) -> None:
        self.last_event = kind
        self.last_event_time = dt_util.utcnow()
        self.last_attempts = values.get("attempts", 0)
        if kind == EVENT_BACK_ONLINE and self._is_on():
            self.problem = False
        self.manager.async_changed()
        self.manager.async_notify(kind, name=self.name, **values)
