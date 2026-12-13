"""Notification helpers for Power Guard.

Not a Home Assistant notify platform: it only sends
messages through existing notify entities and legacy notify actions.
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import (
    CONF_NOTIFY_ENTITIES,
    CONF_NOTIFY_SERVICES,
    EVENT_BACK_ONLINE,
    EVENT_FAILED,
    EVENT_OFF_NO_RETRY,
    EVENT_RESTORED,
    EVENT_UNAVAILABLE,
)

_LOGGER = logging.getLogger(__name__)

MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "title": "Power Guard: {name}",
        EVENT_RESTORED: "{name} switched off by itself and was turned back on (attempt {attempts}).",
        EVENT_FAILED: "{name} switched off by itself. Turning it back on FAILED after {attempts} attempts!",
        EVENT_OFF_NO_RETRY: "{name} switched off by itself (turning back on is disabled).",
        EVENT_UNAVAILABLE: "{name} has been unavailable for {duration}.",
        EVENT_BACK_ONLINE: "{name} is available again.",
    },
    "pl": {
        "title": "Power Guard: {name}",
        EVENT_RESTORED: "{name} wyłączyło się samo i zostało włączone ponownie (próba {attempts}).",
        EVENT_FAILED: "{name} wyłączyło się samo. NIE udało się go włączyć po {attempts} próbach!",
        EVENT_OFF_NO_RETRY: "{name} wyłączyło się samo (ponowne włączanie jest wyłączone).",
        EVENT_UNAVAILABLE: "{name} jest niedostępne od {duration}.",
        EVENT_BACK_ONLINE: "{name} znów jest dostępne.",
    },
}


def format_duration(seconds: int, language: str) -> str:
    """Format a duration as '90 s' or '5 min'."""
    if seconds < 60 or seconds % 60:
        return f"{seconds} s"
    return f"{seconds // 60} min"


def build_message(
    hass: HomeAssistant, kind: str, **values: Any
) -> tuple[str, str]:
    """Return (title, message) in the Home Assistant language."""
    language = "pl" if (hass.config.language or "").startswith("pl") else "en"
    texts = MESSAGES[language]
    if "seconds" in values:
        values["duration"] = format_duration(values.pop("seconds"), language)
    return texts["title"].format(**values), texts[kind].format(**values)


async def async_send(
    hass: HomeAssistant, options: dict[str, Any], title: str, message: str
) -> None:
    """Send a message to every configured target; errors are only logged."""
    data = {"title": title, "message": message}

    if entities := options.get(CONF_NOTIFY_ENTITIES):
        try:
            await hass.services.async_call(
                "notify",
                "send_message",
                data,
                target={ATTR_ENTITY_ID: entities},
                blocking=True,
            )
        except (HomeAssistantError, ValueError) as err:
            _LOGGER.warning("Sending to %s failed: %s", entities, err)

    for action in options.get(CONF_NOTIFY_SERVICES) or []:
        domain, _, service = action.partition(".")
        if domain != "notify" or not service:
            _LOGGER.warning("Ignoring invalid notify action %s", action)
            continue
        try:
            await hass.services.async_call(domain, service, data, blocking=True)
        except (HomeAssistantError, ValueError) as err:
            _LOGGER.warning("Sending via %s failed: %s", action, err)
