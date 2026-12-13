"""Config flow tests."""

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.power_guard.const import DOMAIN

USER_INPUT = {
    "switch_entity": "switch.plug_1",
    "max_attempts": 3.0,
    "retry_delay": 5.0,
    "unavailable_timeout": 120.0,
    "ignore_manual_off": True,
    "notify_entities": ["notify.smtp"],
    "notify_services": ["notify.mobile_app_phone"],
}


async def test_user_flow_creates_entry(hass: HomeAssistant) -> None:
    hass.states.async_set("switch.plug_1", "on", {"friendly_name": "Plug 1"})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], dict(USER_INPUT)
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Plug 1"
    assert result["data"] == {"switch_entity": "switch.plug_1"}
    assert result["options"]["max_attempts"] == 3
    assert isinstance(result["options"]["retry_delay"], int)
    entry = result["result"]
    assert entry.state is config_entries.ConfigEntryState.LOADED


async def test_duplicate_switch_aborts(hass: HomeAssistant) -> None:
    for expected in (FlowResultType.CREATE_ENTRY, FlowResultType.ABORT):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], dict(USER_INPUT)
        )
        assert result["type"] is expected
    assert result["reason"] == "already_configured"


async def test_options_flow(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], dict(USER_INPUT)
    )
    entry = result["result"]

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "max_attempts": 5.0,
            "retry_delay": 10.0,
            "unavailable_timeout": 60.0,
            "ignore_manual_off": False,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["max_attempts"] == 5
    assert entry.options["notify_entities"] == []
    assert entry.state is config_entries.ConfigEntryState.LOADED
