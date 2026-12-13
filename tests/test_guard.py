"""Scenario tests for the guard logic, notifications and entities."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.components.switch import SwitchEntity
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
    setup_test_component_platform,
)

from custom_components.power_guard.const import DOMAIN

SWITCH = "switch.plug_1"
OPTIONS = {
    "max_attempts": 3,
    "retry_delay": 5,
    "unavailable_timeout": 120,
    "ignore_manual_off": True,
    "notify_entities": ["notify.smtp"],
    "notify_services": ["notify.mobile_app_phone"],
}


async def _no_sleep(_seconds: float) -> None:
    await asyncio.sleep(0)


@pytest.fixture(autouse=True)
def fast_sleep():
    with patch("custom_components.power_guard.guard._sleep", _no_sleep):
        yield


class FakeSwitch(SwitchEntity):
    """A Zigbee-like switch: reports state back with a fresh context."""

    _attr_name = "Plug 1"
    _attr_unique_id = "fake_plug_1"
    _attr_should_poll = False

    def __init__(self) -> None:
        self._attr_is_on = True
        self.turn_on_works = True
        self.turn_on_calls = 0

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.turn_on_calls += 1
        if self.turn_on_works:
            self.report("on")

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.report("off")

    def report(self, state: str, context: Context | None = None) -> None:
        self._attr_available = state != "unavailable"
        if state in ("on", "off"):
            self._attr_is_on = state == "on"
        self.async_set_context(context or Context())
        self.async_write_ha_state()


class Env:
    """Fake switch + notify services."""

    def __init__(self, hass: HomeAssistant, switch: FakeSwitch) -> None:
        self.hass = hass
        self.switch = switch
        self.send_message = async_mock_service(hass, "notify", "send_message")
        self.mobile = async_mock_service(hass, "notify", "mobile_app_phone")

    @property
    def turn_on_calls(self) -> int:
        return self.switch.turn_on_calls

    def set(self, state: str, context: Context | None = None) -> None:
        self.switch.report(state, context)

    def messages(self) -> list[str]:
        return [c.data["message"] for c in self.send_message]

    def entity(self, key: str) -> str:
        entry = self.entry
        return er.async_get(self.hass).async_get_entity_id(
            key.split(":")[0], DOMAIN, f"{entry.entry_id}_{key.split(':')[1]}"
        )

    def state(self, key: str) -> str:
        return self.hass.states.get(self.entity(key)).state


async def _fake_switch(hass: HomeAssistant, is_on: bool | None = True) -> FakeSwitch:
    switch = FakeSwitch()
    if is_on is None:
        switch._attr_available = False
    else:
        switch._attr_is_on = is_on
    setup_test_component_platform(hass, "switch", [switch])
    assert await async_setup_component(hass, "switch", {"switch": {"platform": "test"}})
    await hass.async_block_till_done()
    assert hass.states.get(SWITCH) is not None
    return switch


async def _setup(hass: HomeAssistant, **options: Any) -> Env:
    env = Env(hass, await _fake_switch(hass))
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Plug 1",
        data={"switch_entity": SWITCH},
        options={**OPTIONS, **options},
        unique_id=SWITCH,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    env.entry = entry
    return env


async def _settle(hass: HomeAssistant) -> None:
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_entities_created(hass: HomeAssistant) -> None:
    env = await _setup(hass)
    assert env.state("sensor:incidents") == "0"
    assert env.state("binary_sensor:problem") == "off"
    assert env.state("switch:guard") == "on"
    assert env.state("sensor:last_event") == "unknown"
    assert env.entity("button:reset") is not None


async def test_unexpected_off_is_restored(hass: HomeAssistant) -> None:
    env = await _setup(hass)
    env.set("off")
    await _settle(hass)

    assert hass.states.get(SWITCH).state == "on"
    assert env.turn_on_calls == 1
    assert env.state("sensor:incidents") == "1"
    assert env.state("sensor:last_event") == "restored"
    assert env.state("binary_sensor:problem") == "off"
    assert len(env.send_message) == 1
    assert len(env.mobile) == 1
    assert env.send_message[0].data["entity_id"] == ["notify.smtp"]
    assert "turned back on" in env.messages()[0]


async def test_failed_restore(hass: HomeAssistant) -> None:
    env = await _setup(hass)
    env.switch.turn_on_works = False
    env.set("off")
    await _settle(hass)

    assert env.turn_on_calls == 3
    assert env.state("sensor:last_event") == "failed"
    assert env.state("binary_sensor:problem") == "on"
    assert "FAILED after 3 attempts" in env.messages()[0]

    # Someone fixes it by hand -> problem clears
    env.set("on")
    await _settle(hass)
    assert env.state("binary_sensor:problem") == "off"


async def test_manual_off_via_service_is_ignored(hass: HomeAssistant) -> None:
    env = await _setup(hass)
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": SWITCH}, blocking=True
    )
    await _settle(hass)

    assert hass.states.get(SWITCH).state == "off"
    assert env.turn_on_calls == 0
    assert env.state("sensor:incidents") == "0"
    assert not env.send_message


async def test_off_with_user_context_is_ignored(hass: HomeAssistant) -> None:
    env = await _setup(hass)
    env.set("off", context=Context(user_id="abc"))
    await _settle(hass)
    assert env.turn_on_calls == 0


async def test_manual_off_restored_when_not_ignored(hass: HomeAssistant) -> None:
    env = await _setup(hass, ignore_manual_off=False)
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": SWITCH}, blocking=True
    )
    await _settle(hass)
    assert hass.states.get(SWITCH).state == "on"
    assert env.turn_on_calls == 1


async def test_unavailable_long_notifies_and_back_online(hass: HomeAssistant) -> None:
    env = await _setup(hass)
    env.set("unavailable")
    await _settle(hass)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=121))
    await _settle(hass)

    assert env.state("sensor:last_event") == "unavailable"
    assert env.state("binary_sensor:problem") == "on"
    assert env.state("sensor:incidents") == "1"
    assert "unavailable for 2 min" in env.messages()[0]

    env.set("on")
    await _settle(hass)
    assert env.state("sensor:last_event") == "back_online"
    assert env.state("binary_sensor:problem") == "off"
    assert "available again" in env.messages()[1]


async def test_short_unavailable_is_silent(hass: HomeAssistant) -> None:
    env = await _setup(hass)
    env.set("unavailable")
    await _settle(hass)
    env.set("on")
    await _settle(hass)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=300))
    await _settle(hass)
    assert not env.send_message
    assert env.state("sensor:incidents") == "0"


async def test_back_from_unavailable_as_off_is_restored(hass: HomeAssistant) -> None:
    """Power cut: plug drops off the network and comes back off."""
    env = await _setup(hass)
    env.set("unavailable")
    await _settle(hass)
    env.set("off")
    await _settle(hass)
    assert hass.states.get(SWITCH).state == "on"
    assert env.state("sensor:last_event") == "restored"


async def test_guard_disabled(hass: HomeAssistant) -> None:
    env = await _setup(hass)
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": env.entity("switch:guard")}, blocking=True
    )
    await _settle(hass)
    assert env.state("switch:guard") == "off"

    env.set("off")
    await _settle(hass)
    assert env.turn_on_calls == 0
    assert not env.send_message


async def test_off_at_startup_is_ignored(hass: HomeAssistant) -> None:
    env = Env(hass, await _fake_switch(hass, is_on=None))
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Plug 1",
        data={"switch_entity": SWITCH},
        options=OPTIONS,
        unique_id=SWITCH,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    env.set("off")  # first state seen is off
    await _settle(hass)
    assert env.turn_on_calls == 0


async def test_zero_attempts_only_notifies(hass: HomeAssistant) -> None:
    env = await _setup(hass, max_attempts=0)
    env.set("off")
    await _settle(hass)
    assert env.turn_on_calls == 0
    assert env.state("sensor:last_event") == "off_no_retry"
    assert env.state("binary_sensor:problem") == "on"
    assert len(env.send_message) == 1


async def test_polish_messages(hass: HomeAssistant) -> None:
    hass.config.language = "pl"
    env = await _setup(hass)
    env.set("off")
    await _settle(hass)
    assert "zostało włączone ponownie" in env.messages()[0]


async def test_reset_and_persistence(hass: HomeAssistant) -> None:
    env = await _setup(hass)
    env.set("off")
    await _settle(hass)
    assert env.state("sensor:incidents") == "1"

    # Statistics survive a reload
    assert await hass.config_entries.async_reload(env.entry.entry_id)
    await _settle(hass)
    assert env.state("sensor:incidents") == "1"
    assert env.state("sensor:last_event") == "restored"

    await hass.services.async_call(
        "button", "press", {"entity_id": env.entity("button:reset")}, blocking=True
    )
    await _settle(hass)
    assert env.state("sensor:incidents") == "0"
    assert env.state("sensor:last_event") == "unknown"
