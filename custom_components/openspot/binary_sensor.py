"""Binärsensoren."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OpenSpotConfigEntry
from .const import CONNECTED_STATES
from .entity import OpenSpotEntity
from .hub import OpenSpotHub


@dataclass(frozen=True, kw_only=True)
class OSBinaryDescription(BinarySensorEntityDescription):
    value_fn: Callable[[OpenSpotHub], bool | None]
    listen: set[str] | None = None


BINARY: tuple[OSBinaryDescription, ...] = (
    OSBinaryDescription(
        key="connected", device_class=BinarySensorDeviceClass.CONNECTIVITY,
        value_fn=lambda h: h.state in CONNECTED_STATES if h.state is not None else None,
        listen={"state"},
    ),
    OSBinaryDescription(
        key="call_active", icon="mdi:account-voice",
        value_fn=lambda h: h.active_call is not None,
        listen={"calllog"},
    ),
    OSBinaryDescription(
        key="transmitting", icon="mdi:radio-handheld",
        value_fn=lambda h: h.state in (2, 3) if h.state is not None else None,
        listen={"state"},
    ),
    OSBinaryDescription(
        key="firmware_update_available", device_class=BinarySensorDeviceClass.UPDATE,
        value_fn=lambda h: h.fwu.get("state") in (5, 6, 7) if h.fwu.get("state") is not None else None,
        listen={"fwustate"},
    ),
    OSBinaryDescription(
        key="charging", device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda h: bool(h.power.get("charging")) if h.power else None,
        listen={"pwr"},
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: OpenSpotConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities(OpenSpotBinary(entry.runtime_data, d) for d in BINARY)


class OpenSpotBinary(OpenSpotEntity, BinarySensorEntity):
    entity_description: OSBinaryDescription

    def __init__(self, hub: OpenSpotHub, description: OSBinaryDescription) -> None:
        super().__init__(hub, description.key)
        self.entity_description = description
        self.listen = description.listen

    def snapshot(self) -> object:
        return self.is_on

    @property
    def available(self) -> bool:
        # "Verbindung" bleibt verfügbar und zeigt "getrennt", wenn die API weg ist
        if self.entity_description.key == "connected":
            return True
        return super().available

    @property
    def is_on(self) -> bool | None:
        if self.entity_description.key == "connected" and not self.hub.available:
            return False
        return self.entity_description.value_fn(self.hub)
