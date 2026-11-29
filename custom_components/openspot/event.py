"""Ereignis „Anruf beendet" – erscheint im Logbuch, nutzbar in Automationen."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OpenSpotConfigEntry
from .entity import OpenSpotEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: OpenSpotConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([CallEvent(entry.runtime_data, "call")])


class CallEvent(OpenSpotEntity, EventEntity):
    _attr_icon = "mdi:phone-log"
    _attr_event_types = ["call_ended"]
    listen: set[str] = set()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.hub.call_end_listeners.append(self._on_call)
        self.async_on_remove(lambda: self.hub.call_end_listeners.remove(self._on_call))

    @callback
    def _on_call(self, call: dict) -> None:
        self._trigger_event("call_ended", {k: v for k, v in call.items() if v is not None})
        self.async_write_ha_state()
