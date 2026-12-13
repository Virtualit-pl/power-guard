"""Config flow tests."""

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.power_guard.const import DOMAIN

USER_INPUT = {
    "switches": ["switch.plug_1"],
    "max_attempts": 3.0,
    "retry_delay": 5.0,
    "unavailable_timeout": 120.0,
    "ignore_manual_off": True,
    "notify_entities": ["notify.smtp"],
}


async def test_user_flow_creates_single_entry(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], dict(USER_INPUT)
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Power Guard"
    assert result["data"] == {"switches": ["switch.plug_1"]}
    assert result["options"]["max_attempts"] == 3
    assert result["options"]["notify_services"] == []
    await hass.async_block_till_done()
    assert result["result"].state is config_entries.ConfigEntryState.LOADED

    # Only one instance allowed
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_options_flow(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], dict(USER_INPUT)
    )
    entry = result["result"]
    await hass.async_block_till_done()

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
    # switches survive the reload
    assert list(entry.runtime_data.guards) == ["switch.plug_1"]
