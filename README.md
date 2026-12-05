## Deutsche Kurzanleitung

Inoffizielle Home-Assistant-Integration für den SharkRF openSPOT4 DMR-Hotspot.

1. **Home Assistant 2026.11 oder neuer:** Einstellungen -> Marketplace öffnen (HACS ist fest eingebaut), nach **SharkRF openSPOT4** suchen und installieren. *(Im Standard-Katalog, sobald die anstehende Aufnahme gemerged ist.)*
2. **Ältere Versionen / noch nicht im Katalog:** [HACS](https://hacs.xyz/) installieren, dann HACS -> Integrations -> **Custom repositories** -> diese Repository-URL mit Kategorie **Integration** hinzufügen und **SharkRF openSPOT4** installieren.
3. Home Assistant neu starten.
4. Einstellungen -> Geräte & Dienste -> Integration hinzufügen -> "openSPOT" -> IP-Adresse des Hotspots eingeben (Passwort nur, falls in der Weboberfläche vergeben).

**Wichtig:** Der openSPOT4 erlaubt nur EINEN WebSocket-Client. Das Web-Interface im Browser schließen, sonst bekommt Home Assistant keine Verbindung (Close-Code 4000, "Sitzung wird woanders genutzt").