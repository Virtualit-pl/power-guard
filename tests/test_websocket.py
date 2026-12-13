"""Panel, card file and WebSocket API tests."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.power_guard.const import DOMAIN

from .test_guard import OPTIONS, SWITCH, _fake_switch


async def _setup(hass: HomeAssistant, switches: list[str] | None = None) -> MockConfigEntry:
    await _fake_switch(hass)
    hass.states.async_set("switch.other", "on", {"friendly_name": "Other"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Power Guard",
        version=2,
        data={"switches": [SWITCH] if switches is None else switches},
        options=OPTIONS,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _cmd(client, payload: dict[str, Any]) -> dict[str, Any]:
    """Send a command and return its result, skipping subscription events."""
    await client.send_json_auto_id(payload)
    while True:
        msg = await client.receive_json()
        if msg["type"] == "result":
            return msg


async def test_panel_and_js_are_served(hass: HomeAssistant, hass_client) -> None:
    await _setup(hass)
    assert "power-guard" in hass.data["frontend_panels"]
    client = await hass_client()
    resp = await client.get("/power_guard_static/power-guard.js")
    assert resp.status == 200
    assert "power-guard-card" in await resp.text()


async def test_subscribe_and_mutations(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": "power_guard/subscribe"})
    msg = await client.receive_json()
    assert msg["success"]
    msg = await client.receive_json()
    assert msg["type"] == "event"
    assert [s["entity_id"] for s in msg["event"]["switches"]] == [SWITCH]
    assert msg["event"]["switches"][0]["name"] == "Plug 1"

    msg = await _cmd(client, {"type": "power_guard/add", "entity_id": "switch.other"})
    assert msg["success"], msg
    assert {s["entity_id"] for s in msg["result"]["switches"]} == {SWITCH, "switch.other"}

    msg = await _cmd(client, {"type": "power_guard/add", "entity_id": "switch.other"})
    assert not msg["success"]

    msg = await _cmd(
        client,
        {"type": "power_guard/set_switch_enabled", "entity_id": "switch.other", "enabled": False},
    )
    assert msg["success"]
    other = next(s for s in msg["result"]["switches"] if s["entity_id"] == "switch.other")
    assert other["enabled"] is False

    msg = await _cmd(client, {"type": "power_guard/remove", "entity_id": "switch.other"})
    assert msg["success"]
    assert [s["entity_id"] for s in msg["result"]["switches"]] == [SWITCH]

    msg = await _cmd(client, {"type": "power_guard/set_enabled", "enabled": False})
    assert msg["success"] and msg["result"]["enabled"] is False
    assert hass.states.get("switch.power_guard_guard").state == "off"

    msg = await _cmd(client, {"type": "power_guard/reset"})
    assert msg["success"]

    # Data survives a reload (stored)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.enabled is False
    assert list(entry.runtime_data.guards) == [SWITCH]


async def test_turn_on_from_panel(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    switch = hass.states.get(SWITCH)
    assert switch.state == "on"
    await hass.services.async_call("switch", "turn_off", {"entity_id": SWITCH}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(SWITCH).state == "off"

    client = await hass_ws_client(hass)
    msg = await _cmd(client, {"type": "power_guard/turn_on", "entity_id": SWITCH})
    assert msg["success"]
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(SWITCH).state == "on"


async def test_global_entities(hass: HomeAssistant) -> None:
    await _setup(hass)
    assert hass.states.get("binary_sensor.power_guard_problem").state == "off"
    assert hass.states.get("sensor.power_guard_incidents").state == "0"
    assert hass.states.get("switch.power_guard_guard").state == "on"
    # Exactly three entities, independent of the number of switches
    states = [s for s in hass.states.async_entity_ids() if "power_guard" in s]
    assert len(states) == 3


async def test_unload_removes_panel(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert "power-guard" not in hass.data["frontend_panels"]
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_old_entry_fails_migration(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, title="Plug 1", version=1, data={"switch_entity": SWITCH}, options=OPTIONS
    )
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.MIGRATION_ERROR
