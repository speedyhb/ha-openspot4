"""Neustart-Knopf."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OpenSpotConfigEntry
from .api import OpenSpotError
from .entity import OpenSpotEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: OpenSpotConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([RebootButton(entry.runtime_data, "reboot")])


class RebootButton(OpenSpotEntity, ButtonEntity):
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG
    listen: set[str] = set()

    async def async_press(self) -> None:
        try:
            await self.hub.async_reboot()
        except OpenSpotError as err:
            raise HomeAssistantError(f"Neustart fehlgeschlagen: {err}") from err
