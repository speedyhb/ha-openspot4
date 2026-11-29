"""Basis-Entität."""

from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .hub import OpenSpotHub


class OpenSpotEntity(Entity):
    """Gemeinsame Logik: Push-Updates, nur schreiben wenn sich etwas ändert."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    # Nachrichtentypen, auf die die Entität reagiert (None = alle)
    listen: set[str] | None = None

    def __init__(self, hub: OpenSpotHub, key: str) -> None:
        self.hub = hub
        dev = hub.device
        uid = dev.get("uid") or hub.client.host
        self._attr_unique_id = f"{uid}_{key}"
        self._attr_translation_key = key
        hw = str(dev.get("hwver", "")).capitalize()
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, uid)},
            connections={(CONNECTION_NETWORK_MAC, dev["mac"])} if dev.get("mac") else set(),
            manufacturer="SharkRF",
            model=f"openSPOT4 {hw}".strip(),
            name=f"openSPOT4 {hw}".strip(),
            sw_version=str(dev.get("fwver", "")),
            configuration_url=f"http://{hub.client.host}",
        )
        self._last: object = object()

    @property
    def available(self) -> bool:
        return self.hub.available

    def snapshot(self) -> object:
        """Werte, deren Änderung ein Schreiben auslösen soll."""
        return None

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.hub.async_add_listener(self._handle))

    @callback
    def _handle(self, kind: str) -> None:
        if kind not in ("connection", "initial") and self.listen is not None and kind not in self.listen:
            return
        snap = (self.available, self.snapshot())
        if snap == self._last:
            return
        self._last = snap
        self.async_write_ha_state()
