# openSPOT4 for Home Assistant (PRIVATE PRE-RELEASE)

> **STATUS: PRIVAT - noch nicht veroeffentlicht.**
> Private Pre-Release. State names, log messages and default UI strings are English; German labels come from translations/de.json.

Unofficial Home Assistant integration for the [SharkRF openSPOT4](https://sharkrf.com/) DMR (and more) hotspot.
Shows live status data from the hotspot directly in Home Assistant: connection state, connected reflector/repeater, RSSI, BER, battery, call log and more.

> **Disclaimer:** This is a community integration. Not affiliated with or endorsed by SharkRF.
> Protocol documentation: [github.com/sharkrf/osb-http-api](https://github.com/sharkrf/osb-http-api)

## Features

- Live connection status of the hotspot (WebSocket push, updates every 500 ms)
- Connected reflector / repeater / multi-mode connector
- Live call view: callsign, name, destination, talker alias, RSSI
- Call log with last calls (callsign, mode, timeslot, BER, loss, duration)
- Battery status, CPU temperature, WiFi signal, firmware
- Select connector and configuration profile, reboot button
- "Call ended" event for automations

## Installation

### Option A: HACS (custom repository)

1. Make sure [HACS](https://hacs.xyz/) is installed.
2. HACS -> Integrations -> **Custom repositories** -> add this repository URL, category **Integration**.
3. Install **SharkRF openSPOT4** from HACS.
4. Restart Home Assistant.

### Option B: Manual

1. Download the latest release ZIP and unzip it.
2. Copy `custom_components/openspot/` into the `custom_components/` folder of your Home Assistant config directory.
3. Restart Home Assistant.

### Setup

1. Settings -> Devices & Services -> **Add Integration** -> search for **openSPOT**.
2. Enter the IP address of your openSPOT4 (e.g. `192.168.1.50`). Password only if one is set in the web interface.
3. Done - no YAML, no API keys needed.

## Important: only ONE WebSocket client

The openSPOT4 accepts **only a single WebSocket client**. If the hotspot web interface is open in a
browser tab, Home Assistant may not get a connection (close code 4000, "session used elsewhere").

- Close the openSPOT4 web interface when using this integration.
- Do not run a second copy of this integration against the same hotspot.

## Debug logging

```yaml
logger:
  logs:
    custom_components.openspot: debug
```

Restart Home Assistant after changing the logger configuration.

## Compatibility

- Tested with SharkRF openSPOT4 (firmware with the `/gettok`, `/login`, `/check` + WebSocket API).
- The old openSPOT1 `.cgi` endpoints are **not** supported - this integration speaks the newer API only.

## Deutsche Kurzanleitung

Inoffizielle Home-Assistant-Integration fuer den SharkRF openSPOT4 DMR-Hotspot.

1. `custom_components/openspot/` in das Home-Assistant-Konfigurationsverzeichnis kopieren (oder als Custom Repository in HACS einbinden).
2. Home Assistant neu starten.
3. Einstellungen -> Geraete & Dienste -> Integration hinzufuegen -> "openSPOT" -> IP-Adresse des Hotspots eingeben (Passwort nur, falls in der Weboberflaeche vergeben).

**Wichtig:** Der openSPOT4 erlaubt nur EINEN WebSocket-Client. Das Web-Interface im Browser schliessen, sonst bekommt Home Assistant keine Verbindung (Close-Code 4000, "Sitzung wird woanders genutzt").

## License

[MIT](LICENSE)
