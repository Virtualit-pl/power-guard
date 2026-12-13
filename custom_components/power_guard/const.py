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

STORAGE_VERSION: Final = 1

# How long after a turn_off/toggle call an "off" state counts as intentional
INTENTIONAL_OFF_WINDOW: Final = 15  # seconds
# How long to wait for the switch to report "on" after a turn-on attempt
CONFIRM_TIMEOUT: Final = 15  # seconds
MAX_RETRY_DELAY: Final = 3600  # seconds

# Event kinds (also the options of the "last event" enum sensor)
EVENT_RESTORED: Final = "restored"
EVENT_FAILED: Final = "failed"
EVENT_OFF_NO_RETRY: Final = "off_no_retry"
EVENT_UNAVAILABLE: Final = "unavailable"
EVENT_BACK_ONLINE: Final = "back_online"
EVENT_KINDS: Final = [
    EVENT_RESTORED,
    EVENT_FAILED,
    EVENT_OFF_NO_RETRY,
    EVENT_UNAVAILABLE,
    EVENT_BACK_ONLINE,
]
