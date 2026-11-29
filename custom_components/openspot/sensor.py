"""Sensoren."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OpenSpotConfigEntry
from .const import CONNECTOR_NAMES, FWU_STATE_NAMES, MODEM_MODES, STATE_NAMES
from .entity import OpenSpotEntity
from .hub import OpenSpotHub


def _call(key: str) -> Callable[[OpenSpotHub], Any]:
    return lambda h: (h.active_call or {}).get(key)


def _call_attrs(h: OpenSpotHub) -> dict[str, Any]:
    c = h.active_call or {}
    return {k: c.get(k) for k in ("callsign", "name", "city", "state", "country", "dst", "mode",
                                   "timeslot", "direction", "talker_alias", "rssi", "started")}


@dataclass(frozen=True, kw_only=True)
class OSSensorDescription(SensorEntityDescription):
    value_fn: Callable[[OpenSpotHub], Any]
    attrs_fn: Callable[[OpenSpotHub], dict[str, Any] | None] = lambda h: None
    listen: set[str] | None = field(default=None)


CALL_MSGS = {"calllog", "callupdate", "csd", "ta"}

SENSORS: tuple[OSSensorDescription, ...] = (
    OSSensorDescription(
        key="status", icon="mdi:radio-tower", device_class=SensorDeviceClass.ENUM,
        options=list(dict.fromkeys(STATE_NAMES.values())),
        value_fn=lambda h: STATE_NAMES.get(h.state) if h.state is not None else None,
        listen={"state"},
    ),
    OSSensorDescription(
        key="connected_to", icon="mdi:server-network",
        value_fn=lambda h: h.connected_to or h.server,
        attrs_fn=lambda h: {"server": h.server},
        listen={"connectedto"},
    ),
    OSSensorDescription(
        key="connector", icon="mdi:connection",
        value_fn=lambda h: CONNECTOR_NAMES.get(h.connector) if h.connector is not None else None,
        listen={"connector"},
    ),
    OSSensorDescription(
        key="modem_mode", icon="mdi:sine-wave",
        value_fn=lambda h: MODEM_MODES.get(h.modem_mode) if h.modem_mode is not None else None,
        listen={"modemmode"},
    ),
    # --- Live-Anruf ---
    OSSensorDescription(
        key="caller", icon="mdi:account-voice",
        value_fn=_call("callsign"), attrs_fn=_call_attrs, listen=CALL_MSGS,
    ),
    OSSensorDescription(
        key="caller_name", icon="mdi:card-account-details",
        value_fn=_call("name"), listen=CALL_MSGS,
    ),
    OSSensorDescription(
        key="call_destination", icon="mdi:pound",
        value_fn=_call("dst"), listen=CALL_MSGS,
    ),
    OSSensorDescription(
        key="talker_alias", icon="mdi:tag-text",
        value_fn=_call("talker_alias"), listen=CALL_MSGS,
    ),
    OSSensorDescription(
        key="call_rssi", icon="mdi:signal",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        value_fn=_call("rssi"), listen=CALL_MSGS,
    ),
    # --- Logbuch ---
    OSSensorDescription(
        key="last_call", icon="mdi:history",
        value_fn=lambda h: (
            f"{h.last_call.get('callsign')} → {h.last_call.get('dst')}" if h.last_call else None
        ),
        attrs_fn=lambda h: {**(h.last_call or {}), "history": list(h.history)},
        listen={"calllog", "csd"},
    ),
    # --- Akku & System ---
    OSSensorDescription(
        key="battery", device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE, state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda h: h.power.get("percent") if h.power.get("detected") else None,
        attrs_fn=lambda h: {
            "remaining_min": h.power.get("remaining_min"),
            "voltage_mv": h.power.get("mv"),
            "current_ma": h.power.get("curr_ma"),
        },
        listen={"pwr"},
    ),
    OSSensorDescription(
        key="cpu_temperature", device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT, entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda h: h.power.get("cpu_temp"), listen={"pwr"},
    ),
    OSSensorDescription(
        key="battery_remaining", icon="mdi:timer-sand", device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES, entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda h: h.power.get("remaining_min") or None, listen={"pwr"},
    ),
    OSSensorDescription(
        key="wifi_rssi", icon="mdi:wifi", device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT, entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda h: h.wifi_rssi or None, listen={"wifirssi"},
    ),
    OSSensorDescription(
        key="boot_time", device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda h: h.boot_time, listen={"time"},
    ),
    # --- Firmware-Update ---
    OSSensorDescription(
        key="firmware_update_state", icon="mdi:cloud-check", device_class=SensorDeviceClass.ENUM,
        options=list(dict.fromkeys(FWU_STATE_NAMES.values())),
        value_fn=lambda h: FWU_STATE_NAMES.get(h.fwu.get("state")) if h.fwu else None,
        attrs_fn=lambda h: {
            k: v for k, v in h.fwu.items() if k != "state" and v not in (None, 0, "")
        } or None,
        listen={"fwustate"},
    ),
    OSSensorDescription(
        key="firmware_update_progress", icon="mdi:progress-download",
        native_unit_of_measurement=PERCENTAGE, state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda h: h.fwu.get("progress") if h.fwu.get("state") in (9, 13) else None,
        listen={"fwustate"},
    ),
    OSSensorDescription(
        key="firmware_update_info", icon="mdi:update",
        value_fn=lambda h: ", ".join(
            f"{p.get('name')} {p.get('version')}" for p in h.fwu_parts
        ) or None,
        attrs_fn=lambda h: {p.get("name", "part"): p for p in h.fwu_parts} or None,
        listen={"fwuinfo"},
    ),
    OSSensorDescription(
        key="firmware", icon="mdi:chip", entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda h: h.info.get("frwver") or h.device.get("fwver"),
        attrs_fn=lambda h: {k: h.info.get(k) for k in ("hwrel", "hwver", "frwts", "blver", "uid") if k in h.info},
        listen={"info"},
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: OpenSpotConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hub = entry.runtime_data
    async_add_entities(OpenSpotSensor(hub, d) for d in SENSORS)


class OpenSpotSensor(OpenSpotEntity, SensorEntity):
    entity_description: OSSensorDescription
    _unrecorded_attributes = frozenset({"history"})

    def __init__(self, hub: OpenSpotHub, description: OSSensorDescription) -> None:
        super().__init__(hub, description.key)
        self.entity_description = description
        self.listen = description.listen

    def snapshot(self) -> object:
        d = self.entity_description
        attrs = d.attrs_fn(self.hub)
        return (d.value_fn(self.hub), repr(attrs))

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.hub)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return self.entity_description.attrs_fn(self.hub)
