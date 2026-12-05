# openSPOT4 for Home Assistant

![](https://img.shields.io/github/v/release/speedyhb/ha-openspot4?label=Version&color=blue)
![](https://img.shields.io/github/downloads/speedyhb/ha-openspot4/total?label=Downloads&color=brightgreen)
![](https://img.shields.io/badge/License-MIT-green)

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
- Firmware update sensors: update state, progress, available versions, "Update available"
- Select connector and configuration profile, reboot button
- "Call ended" event for automations

## Installation

### Option A: Marketplace / HACS

1. **Home Assistant 2026.11 or newer:** Open **Settings -> Marketplace** (HACS is built in), search for **SharkRF openSPOT4** and install it. *(Available in the default catalog once the pending inclusion is merged; see below.)*
2. **Older versions / not yet in the catalog:** Install [HACS](https://hacs.xyz/), then HACS -> Integrations -> **Custom repositories** -> add this repository URL with category **Integration**, and install **SharkRF openSPOT4**.
3. Restart Home Assistant.

### Option B: Manual

1. Download the latest release ZIP and unzip it.
2. Copy `custom_components/openspot/` into the `custom_components/` folder of your Home Assistant config directory.
3. Restart Home Assistant.

### Setup

1. Settings -> Devices & Services -> **Add Integration** -> search for **openSPOT**.
2. Enter the IP address of your openSPOT4 (e.g. `192.168.1.50`). Password only if one is set in the web interface.
3. Done - no YAML, no API keys needed.

## Firmware update sensors

Available since v1.2.0. These entities only **show** the update status, they do not install updates.

| Entity | Type | Description |
|---|---|---|
| Firmware update state | Sensor | Current step, e.g. "Up to date" or "Downloading" |
| Firmware update progress | Sensor (%) | Only has a value while downloading or verifying stored data |
| Available updates | Sensor | Names and versions reported by the hotspot |
| Update available | Binary sensor | On when a firmware and/or data update is available |

> Values stay "unknown" until the hotspot sends its first update message.
> "Update available" turns off as soon as the download is being prepared.

## Dashboard example

In the [`examples/`](examples/) folder you find a ready-made dashboard view from a real setup:
live call display with a large callsign, a table of recent calls (time, callsign, TG, duration, BER),
status tiles (battery, Wi-Fi, CPU, firmware) and controls (connector, profile, reboot with confirmation).

> **Please note:** The entity IDs in the example file (e.g. `sensor.buro_openspot4_pro_status`) are
> **device-specific** - Home Assistant assigns them per device when the integration is set up, so they
> are different in every installation. They are **not** adjusted automatically. After copying the view,
> replace all entity IDs with your own - you find them under Settings -> Devices & Services -> openSPOT
> (e.g. click on an entity and check its ID), or use a find-and-replace on the device-name prefix.

## Important: only ONE WebSocket client

The openSPOT4 accepts **only a single WebSocket client**. If the hotspot web interface was open in a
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

- Tested with openSPOT4 Pro (current firmware). Feedback from owners of other openSPOT4 variants
  (and other modes: C4FM, D-STAR, NXDN, P25, POCSAG) is very welcome.
- The old openSPOT1 `.cgi` endpoints are **not** supported - this integration speaks the newer API only.

## Deutsche Kurzanleitung

Inoffizielle Home-Assistant-Integration für den SharkRF openSPOT4 DMR-Hotspot.

1. **Home Assistant 2026.11 oder neuer:** Einstellungen -> Marketplace öffnen (HACS ist fest eingebaut), nach **SharkRF openSPOT4** suchen und installieren. *(Im Standard-Katalog, sobald die anstehende Aufnahme gemerged ist.)*
2. **Ältere Versionen / noch nicht im Katalog:** [HACS](https://hacs.xyz/) installieren, dann HACS -> Integrations -> **Custom repositories** -> diese Repository-URL mit Kategorie **Integration** hinzufügen und **SharkRF openSPOT4** installieren.
3. Home Assistant neu starten.
4. Einstellungen -> Geräte & Dienste -> Integration hinzufügen -> "openSPOT" -> IP-Adresse des Hotspots eingeben (Passwort nur, falls in der Weboberfläche vergeben).

**Wichtig:** Der openSPOT4 erlaubt nur EINEN WebSocket-Client. Das Web-Interface im Browser schließen, sonst bekommt Home Assistant keine Verbindung (Close-Code 4000, "Sitzung wird woanders genutzt").

**Firmware-Updates (ab v1.2.0):** Die Entitäten zeigen den Update-Stand nur an, sie installieren nichts.

| Entität | Typ | Beschreibung |
|---|---|---|
| Firmware-Update-Status | Sensor | Aktueller Schritt, z. B. "Up to date" oder "Downloading" |
| Firmware-Update-Fortschritt | Sensor (%) | Hat nur beim Herunterladen oder Prüfen der gespeicherten Daten einen Wert |
| Verfügbare Updates | Sensor | Vom Hotspot gemeldete Namen und Versionen |
| Update verfügbar | Binärsensor | An, wenn ein Firmware- und/oder Daten-Update bereitsteht |

Bis zur ersten Update-Meldung des Hotspots sind die Werte unbekannt. "Update verfügbar" geht aus, sobald der Download vorbereitet wird.

**Dashboard-Beispiel:** Im Ordner [`examples/`](examples/) liegt eine fertige Ansicht (Live-Anruf, Anruf-Tabelle, Status, Steuerung). Die Entity-IDs im Beispiel sind gerätebezogen und müssen nach dem Kopieren an die eigenen IDs angepasst werden - das geht nicht automatisch.

## License

[MIT](LICENSE)
