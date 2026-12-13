"""Constants for the Power Guard integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "power_guard"

# Config entry data (set once, cannot be changed in options)
CONF_SWITCH_ENTITY: Final = "switch_entity"

# Options (changeable later via "Configure")
CONF_MAX_ATTEMPTS: Final = "max_attempts"
CONF_RETRY_DELAY: Final = "retry_delay"
CONF_UNAVAILABLE_TIMEOUT: Final = "unavailable_timeout"
CONF_IGNORE_MANUAL_OFF: Final = "ignore_manual_off"
CONF_NOTIFY_ENTITIES: Final = "notify_entities"
CONF_NOTIFY_SERVICES: Final = "notify_services"

DEFAULT_MAX_ATTEMPTS: Final = 3
DEFAULT_RETRY_DELAY: Final = 5  # seconds, doubled after every failed attempt
DEFAULT_UNAVAILABLE_TIMEOUT: Final = 120  # seconds
DEFAULT_IGNORE_MANUAL_OFF: Final = True

# Legacy notify actions that must not be offered as targets
EXCLUDED_NOTIFY_SERVICES: Final = frozenset(
    {"send_message", "persistent_notification", "notify"}
)
