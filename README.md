# Escea Fireplace (NCAPI) for Home Assistant

Local control of Generation 3 (Wi-Fi) Escea gas fireplaces, such as the DFS730,
through Escea's Network Communication API (NCAPI): HTTP and JSON on port 80. No cloud.

Built on [aioescea](https://github.com/olliemaller/aioescea). Unofficial; not affiliated with Escea.

## What you get

| Entity | What it does |
|---|---|
| Climate | On/off, target temperature (10–38 °C), room temperature, presets *Normal*, *Fan boost*, *Flame effect* (gas fires only) |
| Sensor: State | What the fire is doing: off, starting, igniting, heating, pilot only, shutting down, error, … |
| Sensor: Room temperature | From the fire's remote; unknown while the remote is out of contact |
| Binary sensor: Remote | Whether the fire has heard from its remote recently. The fire won't start without it |
| Binary sensor: Errors | The fire has stored errors, or is in its error state |

The fire is polled every 15 seconds.

## Before you start

1. Fire firmware 1.5.9 or later.
2. In the Escea Smartheat app, connect to the fire by Bluetooth, open **Fire Settings** and turn on **Escea NCAPI Settings**.
3. Reserve the fire's IP address in your router (it's on the app's Wi-Fi settings page). The fire can't be found by broadcast.
4. Home Assistant must be able to reach the fire on TCP port 80.

## Install

With [HACS](https://hacs.xyz/): **HACS → ⋮ → Custom repositories**, add this repository's URL as an *Integration*, install **Escea Fireplace (NCAPI)**, then restart Home Assistant.

Manually: copy `custom_components/escea_ncapi` into your Home Assistant `config/custom_components/` folder and restart.

Then **Settings → Devices & services → Add integration → Escea Fireplace (NCAPI)** and enter the fire's IP address. If the address changes later, use **Reconfigure** on the integration.

## Development

```bash
pip install -r requirements_test.txt ruff
pytest
ruff check .
```
