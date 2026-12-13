"""WebSocket API used by the Power Guard panel and card."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, SIGNAL_UPDATE
from .manager import PowerGuardManager


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register the commands (once per Home Assistant run)."""
    for command in (
        ws_subscribe,
        ws_add,
        ws_remove,
        ws_set_enabled,
        ws_set_switch_enabled,
        ws_reset,
        ws_turn_on,
    ):
        websocket_api.async_register_command(hass, command)


def _manager(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> PowerGuardManager | None:
    manager: PowerGuardManager | None = hass.data.get(DOMAIN)
    if manager is None:
        connection.send_error(msg["id"], "not_loaded", "Power Guard is not set up")
    return manager


@websocket_api.websocket_command({vol.Required("type"): "power_guard/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send the current data now and after every change."""
    if (manager := _manager(hass, connection, msg)) is None:
        return

    @callback
    def forward() -> None:
        current: PowerGuardManager | None = hass.data.get(DOMAIN)
        if current is not None:
            connection.send_message(
                websocket_api.event_message(msg["id"], current.as_dict())
            )

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, SIGNAL_UPDATE, forward
    )
    connection.send_result(msg["id"])
    connection.send_message(websocket_api.event_message(msg["id"], manager.as_dict()))


def _mutation(schema: dict[Any, Any]):
    """Admin-only command that answers with the new data."""

    def decorator(func):
        @websocket_api.websocket_command(schema)
        @websocket_api.require_admin
        @callback
        def handler(
            hass: HomeAssistant,
            connection: websocket_api.ActiveConnection,
            msg: dict[str, Any],
        ) -> None:
            if (manager := _manager(hass, connection, msg)) is None:
                return
            try:
                func(hass, manager, msg)
            except (KeyError, ValueError) as err:
                connection.send_error(msg["id"], "invalid", str(err))
                return
            connection.send_result(msg["id"], manager.as_dict())

        return handler

    return decorator


@_mutation({vol.Required("type"): "power_guard/add", vol.Required(ATTR_ENTITY_ID): cv.entity_id})
def ws_add(hass: HomeAssistant, manager: PowerGuardManager, msg: dict[str, Any]) -> None:
    manager.async_add_switch(msg[ATTR_ENTITY_ID])


@_mutation({vol.Required("type"): "power_guard/remove", vol.Required(ATTR_ENTITY_ID): cv.entity_id})
def ws_remove(hass: HomeAssistant, manager: PowerGuardManager, msg: dict[str, Any]) -> None:
    manager.async_remove_switch(msg[ATTR_ENTITY_ID])


@_mutation({vol.Required("type"): "power_guard/set_enabled", vol.Required("enabled"): bool})
def ws_set_enabled(hass: HomeAssistant, manager: PowerGuardManager, msg: dict[str, Any]) -> None:
    manager.async_set_enabled(msg["enabled"])


@_mutation(
    {
        vol.Required("type"): "power_guard/set_switch_enabled",
        vol.Required(ATTR_ENTITY_ID): cv.entity_id,
        vol.Required("enabled"): bool,
    }
)
def ws_set_switch_enabled(
    hass: HomeAssistant, manager: PowerGuardManager, msg: dict[str, Any]
) -> None:
    manager.guards[msg[ATTR_ENTITY_ID]].async_set_enabled(msg["enabled"])


@_mutation({vol.Required("type"): "power_guard/reset", vol.Optional(ATTR_ENTITY_ID): cv.entity_id})
def ws_reset(hass: HomeAssistant, manager: PowerGuardManager, msg: dict[str, Any]) -> None:
    manager.async_reset(msg.get(ATTR_ENTITY_ID))


@_mutation({vol.Required("type"): "power_guard/turn_on", vol.Required(ATTR_ENTITY_ID): cv.entity_id})
def ws_turn_on(hass: HomeAssistant, manager: PowerGuardManager, msg: dict[str, Any]) -> None:
    entity_id = msg[ATTR_ENTITY_ID]
    if entity_id not in manager.guards:
        raise KeyError(entity_id)
    manager.async_create_task(
        hass.services.async_call(
            "switch", "turn_on", {ATTR_ENTITY_ID: entity_id}, blocking=True
        ),
        f"manual turn_on {entity_id}",
    )
