# Power Guard

Home Assistant integration that guards switches (for example Zigbee plugs):

- detects when a switch turns **off by itself** or becomes **unavailable**,
- turns it **back on** with a limited number of attempts and growing delays,
- sends **notifications** to any notify entity (email via SMTP, the Companion app) and to legacy `notify.*` actions,
- exposes statistics as entities (event counter, last event, problem sensor, guard on/off switch).

> Status: **work in progress** – step 1 (skeleton and UI configuration).

## Installation (Marketplace, Home Assistant 2026.11+)

1. **Settings → Marketplace** → menu (⋮) → **Custom repositories**.
2. Add `https://github.com/Virtualit-pl/power-guard` with the type **Integration**.
3. Install **Power Guard** and restart Home Assistant.
4. **Settings → Devices & services → Add integration → Power Guard**.

Add the integration once per switch you want to guard.

## Configuration

| Option | Default | Description |
|---|---|---|
| Maximum turn-on attempts | 3 | 0 = only notify |
| First retry delay | 5 s | Doubles after every failed attempt |
| Report unavailable after | 120 s | |
| Ignore turning off from Home Assistant | on | A switch turned off by a user in HA stays off |
| Notification targets | – | notify entities, e.g. SMTP or phone |
| Legacy notify actions | – | e.g. `notify.mobile_app_phone` |

## License

MIT
