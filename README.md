# Power Guard

Home Assistant integration that guards switches (for example Zigbee plugs that sometimes switch off by themselves).

- Detects when a switch turns **off by itself** or stays **unavailable** for too long.
- Turns it **back on**: a limited number of attempts, each delay twice as long as the previous one (5 s, 10 s, 20 s… by default, max. 1 h).
- Leaves it alone when it was **turned off on purpose** from Home Assistant (UI, app, automation, script, voice), unless you disable that option.
- Sends **notifications** to notify entities (e-mail via the SMTP integration, the Companion app) and to legacy `notify.*` actions. Messages are in Polish or English, following the Home Assistant language.
- Exposes the state as entities.

## Entities (one device per guarded switch)

| Entity | Description |
|---|---|
| `binary_sensor …_problem` | On while the switch is off / unavailable and not recovered |
| `sensor …_incidents` | Number of incidents (unexpected switch-offs + unavailability) |
| `sensor …_last_event` | `restored`, `failed`, `off_no_retry`, `unavailable`, `back_online` (attribute `attempts`) |
| `sensor …_last_event_time` | When the last event happened |
| `switch …_guard` | Guard on/off – turn it off for maintenance |
| `button …_reset_statistics` | Resets the counter, last event and problem flag |

Statistics survive restarts of Home Assistant.

## How "on purpose" is detected

A switch-off counts as intentional when, within 15 s before it, Home Assistant called `switch.turn_off`, `switch.toggle`, `homeassistant.turn_off` or `homeassistant.toggle` for that switch (by entity, device, area or label), or when the state change carries a user. This also works for Zigbee2MQTT, where the plug reports its new state in a separate message.

Limitations:

- Pressing the **button on the plug itself** looks exactly like a spontaneous switch-off, so the guard turns the plug back on. Turn the guard switch off if you need the plug off for longer.
- The guard reacts only to changes it sees while running. If a plug is already off when Home Assistant starts, it is left alone.

## Tip for Zigbee2MQTT

If plugs switch off after short power cuts, first set `power_on_behavior` (or `power_outage_memory` on some Tuya plugs) to `on` or `previous` in Zigbee2MQTT. Power Guard then only has to handle the remaining cases.

## Installation

### Marketplace (Home Assistant 2026.11+), once the repository is public

1. **Settings → Marketplace** → menu (⋮) → **Custom repositories**.
2. Add `https://github.com/Virtualit-pl/power-guard` with the type **Integration**.
3. Install **Power Guard** and restart Home Assistant.

### Manual

Copy `custom_components/power_guard` to `/config/custom_components/power_guard` and restart Home Assistant.

### Setup

**Settings → Devices & services → Add integration → Power Guard**. Add it once per switch.

## Options

| Option | Default | Description |
|---|---|---|
| Maximum turn-on attempts | 3 | 0 = only notify |
| First retry delay | 5 s | Doubles after every failed attempt |
| Report unavailable after | 120 s | |
| Ignore turning off from Home Assistant | on | Intentional switch-offs stay off |
| Notification targets | – | notify entities, e.g. SMTP e-mail or a phone |
| Legacy notify actions | – | e.g. `notify.mobile_app_phone` |

## Development

```bash
pip install pytest-homeassistant-custom-component
python -m pytest
```

## License

MIT
