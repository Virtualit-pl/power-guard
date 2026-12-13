# Power Guard

Home Assistant integration that keeps switches on – for example Zigbee plugs that sometimes switch off by themselves.

- Detects when a switch turns **off by itself** or stays **unavailable** for too long.
- Turns it **back on**: a limited number of attempts, each delay twice as long as the previous one (5 s, 10 s, 20 s… by default, max. 1 h).
- Leaves it alone when it was **turned off on purpose** from Home Assistant (UI, app, automation, script, voice).
- Sends **notifications** to notify entities (e-mail via the SMTP integration, the Companion app) and to legacy `notify.*` actions, in Polish or English (follows the Home Assistant language).
- **One integration for all switches**, managed in its own **sidebar panel**, plus a **dashboard card**.
- Only **three entities** in total, no matter how many switches are guarded.

## Panel

After setup a **Power Guard** item appears in the sidebar (administrators only). There you can:

- add and remove guarded switches,
- see the state, status (OK / problem / turning on / paused), incidents and the last event of every switch,
- pause the guard for a single switch or for all of them,
- turn a switch on, reset statistics, open the settings.

## Dashboard card

The card is loaded automatically – no resource to add. Edit a dashboard → **Add card** → search for **Power Guard**, or use YAML:

```yaml
type: custom:power-guard-card
title: Power Guard      # optional
show_ok: false          # optional: show only switches with problems
```

## Entities

| Entity | Description |
|---|---|
| `binary_sensor.power_guard_problem` | On while any guarded switch has a problem; attributes `switches` and `names` list them |
| `sensor.power_guard_incidents` | Total number of incidents; attribute `per_switch` |
| `switch.power_guard_guard` | Guard on/off for all switches (maintenance mode) |

## How "on purpose" is detected

A switch-off counts as intentional when, within 15 s before it, Home Assistant called `switch.turn_off`, `switch.toggle`, `homeassistant.turn_off` or `homeassistant.toggle` for that switch (by entity, device, area or label), or when the state change carries a user. This also works with Zigbee2MQTT, where the plug reports its new state in a separate message.

Limitations:

- Pressing the **button on the plug itself** looks exactly like a spontaneous switch-off, so the plug is turned back on. Pause that switch in the panel if you need it off.
- The guard reacts only to changes it sees while running. A switch that is already off when Home Assistant starts is left alone.

## Tip for Zigbee2MQTT

If plugs switch off after short power cuts, also set `power_on_behavior` (or `power_outage_memory` on some Tuya plugs) to `on` or `previous` in Zigbee2MQTT.

## Installation

### Marketplace (Home Assistant 2026.11+)

1. **Settings → Marketplace** → menu (⋮) → **Custom repositories**.
2. Add `https://github.com/Virtualit-pl/power-guard` with the type **Integration**.
3. Install **Power Guard** and restart Home Assistant.

### Manual

Copy `custom_components/power_guard` to `/config/custom_components/power_guard` and restart Home Assistant.

### Setup

**Settings → Devices & services → Add integration → Power Guard.** Choose notification targets and, optionally, the first switches. Everything else is done in the panel.

### Upgrading from 0.1 / 0.2

Nothing to do: after updating and restarting Home Assistant, the old entries (one per switch, shown under Helpers) are merged automatically into one Power Guard entry, and all their switches appear in the panel. The old per-switch entities are removed; statistics start from zero.

## Options

| Option | Default | Description |
|---|---|---|
| Notification targets | – | notify entities, e.g. SMTP e-mail or a phone |
| Legacy notify actions | – | e.g. `notify.mobile_app_phone` |
| Maximum turn-on attempts | 3 | 0 = only notify |
| First retry delay | 5 s | Doubles after every failed attempt |
| Report unavailable after | 120 s | |
| Ignore turning off from Home Assistant | on | Intentional switch-offs stay off |

## Releases

A release is created automatically by GitHub Actions whenever `version` in `manifest.json` changes on `main`.

## Development

```bash
pip install pytest-homeassistant-custom-component home-assistant-frontend
python -m pytest
```

## License

MIT
