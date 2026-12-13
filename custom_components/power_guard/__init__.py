"""Power Guard: keeps switches on, turns them back on and notifies."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store

from . import websocket
from .const import (
    CONF_SWITCHES,
    DOMAIN,
    FRONTEND_FILE,
    PANEL_URL_PATH,
    STATIC_URL,
    STORAGE_KEY,
    STORAGE_VERSION,
    VERSION,
)
from .manager import PowerGuardManager

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
    Platform.SWITCH,
]

type PowerGuardConfigEntry = ConfigEntry[PowerGuardManager]

_REGISTERED = f"{DOMAIN}_registered"


async def _async_register_frontend(hass: HomeAssistant) -> None:
    """Serve the JS file, load the card everywhere and register the API (once)."""
    if hass.data.get(_REGISTERED):
        return
    hass.data[_REGISTERED] = True
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), False)]
    )
    frontend.add_extra_js_url(hass, f"{STATIC_URL}/{FRONTEND_FILE}?v={VERSION}")
    websocket.async_register(hass)


async def async_setup_entry(hass: HomeAssistant, entry: PowerGuardConfigEntry) -> bool:
    """Set up Power Guard."""
    await _async_register_frontend(hass)

    manager = PowerGuardManager(hass, entry)
    await manager.async_start()
    entry.runtime_data = manager
    hass.data[DOMAIN] = manager

    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name="power-guard-panel",
        sidebar_title="Power Guard",
        sidebar_icon="mdi:shield-check",
        module_url=f"{STATIC_URL}/{FRONTEND_FILE}?v={VERSION}",
        require_admin=True,
        config={},
    )

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PowerGuardConfigEntry) -> bool:
    """Unload Power Guard."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
        await entry.runtime_data.async_stop()
        hass.data.pop(DOMAIN, None)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Delete the stored list of switches when the integration is removed."""
    await Store(hass, STORAGE_VERSION, STORAGE_KEY).async_remove()


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Merge 0.1/0.2 entries (one per switch) into a single 0.3 entry.

    The first old entry becomes the new entry and takes over the switches of
    all other old entries; the other old entries are removed.
    """
    if entry.version != 1:
        return True

    old_entries = sorted(
        (e for e in hass.config_entries.async_entries(DOMAIN) if e.version == 1),
        key=lambda e: e.entry_id,
    )
    if entry.entry_id != old_entries[0].entry_id:
        # Will be removed by the migration of the first old entry
        return False

    switches = [
        e.data["switch_entity"] for e in old_entries if e.data.get("switch_entity")
    ]
    options = {k: v for k, v in entry.options.items()}
    ent_reg = er.async_get(hass)
    for registry_entry in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
        if not registry_entry.unique_id.endswith(("_problem", "_incidents", "_guard")):
            ent_reg.async_remove(registry_entry.entity_id)
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()

    hass.config_entries.async_update_entry(
        entry,
        title="Power Guard",
        unique_id=None,
        data={CONF_SWITCHES: switches},
        options=options,
        version=2,
    )
    for other in old_entries[1:]:
        hass.async_create_task(hass.config_entries.async_remove(other.entry_id))
        await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{other.entry_id}").async_remove()
    _LOGGER.info("Migrated %s old Power Guard entries: %s", len(old_entries), switches)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
