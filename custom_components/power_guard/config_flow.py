"""Config flow for Power Guard (one entry for all switches)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from .const import (
    CONF_IGNORE_MANUAL_OFF,
    CONF_MAX_ATTEMPTS,
    CONF_NOTIFY_ENTITIES,
    CONF_NOTIFY_SERVICES,
    CONF_RETRY_DELAY,
    CONF_SWITCHES,
    CONF_UNAVAILABLE_TIMEOUT,
    DEFAULT_IGNORE_MANUAL_OFF,
    DEFAULT_MAX_ATTEMPTS,
    DEFAULT_RETRY_DELAY,
    DEFAULT_UNAVAILABLE_TIMEOUT,
    DOMAIN,
    EXCLUDED_NOTIFY_SERVICES,
)

DEFAULT_OPTIONS: dict[str, Any] = {
    CONF_MAX_ATTEMPTS: DEFAULT_MAX_ATTEMPTS,
    CONF_RETRY_DELAY: DEFAULT_RETRY_DELAY,
    CONF_UNAVAILABLE_TIMEOUT: DEFAULT_UNAVAILABLE_TIMEOUT,
    CONF_IGNORE_MANUAL_OFF: DEFAULT_IGNORE_MANUAL_OFF,
    CONF_NOTIFY_ENTITIES: [],
    CONF_NOTIFY_SERVICES: [],
}


def _legacy_notify_services(hass: HomeAssistant) -> list[str]:
    """Return legacy notify actions, e.g. notify.mobile_app_phone."""
    services = hass.services.async_services().get("notify", {})
    return sorted(
        f"notify.{name}" for name in services if name not in EXCLUDED_NOTIFY_SERVICES
    )


def _options_schema(hass: HomeAssistant) -> vol.Schema:
    """Schema shared by the setup step and the options flow."""
    seconds = {"step": 1, "unit_of_measurement": "s", "mode": selector.NumberSelectorMode.BOX}
    return vol.Schema(
        {
            vol.Optional(CONF_NOTIFY_ENTITIES): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="notify", multiple=True)
            ),
            vol.Optional(CONF_NOTIFY_SERVICES): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_legacy_notify_services(hass),
                    multiple=True,
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(CONF_MAX_ATTEMPTS): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=10, step=1, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Required(CONF_RETRY_DELAY): selector.NumberSelector(
                selector.NumberSelectorConfig(min=1, max=600, **seconds)
            ),
            vol.Required(CONF_UNAVAILABLE_TIMEOUT): selector.NumberSelector(
                selector.NumberSelectorConfig(min=10, max=3600, **seconds)
            ),
            vol.Required(CONF_IGNORE_MANUAL_OFF): selector.BooleanSelector(),
        }
    )


def _normalize(user_input: dict[str, Any]) -> dict[str, Any]:
    """Number selectors return floats; store whole numbers as int."""
    options = {**DEFAULT_OPTIONS, **user_input}
    for key in (CONF_MAX_ATTEMPTS, CONF_RETRY_DELAY, CONF_UNAVAILABLE_TIMEOUT):
        options[key] = int(options[key])
    return options


class PowerGuardConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up Power Guard once; switches are managed in the panel."""

    VERSION = 2

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            switches = user_input.pop(CONF_SWITCHES, [])
            return self.async_create_entry(
                title="Power Guard",
                data={CONF_SWITCHES: switches},
                options=_normalize(user_input),
            )

        schema = vol.Schema(
            {
                vol.Optional(CONF_SWITCHES): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="switch", multiple=True)
                )
            }
        ).extend(_options_schema(self.hass).schema)
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, DEFAULT_OPTIONS),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return PowerGuardOptionsFlow()


class PowerGuardOptionsFlow(OptionsFlow):
    """Change notifications and retry settings."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=_normalize(user_input))
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                _options_schema(self.hass),
                {**DEFAULT_OPTIONS, **self.config_entry.options},
            ),
        )
