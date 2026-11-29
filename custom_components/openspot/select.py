"""Auswahl: Connector und Konfigurationsprofil."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OpenSpotConfigEntry
from .api import OpenSpotError
from .const import CONNECTOR_NAMES
from .entity import OpenSpotEntity
from .hub import OpenSpotHub


async def async_setup_entry(
    hass: HomeAssistant, entry: OpenSpotConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hub = entry.runtime_data
    async_add_entities([ConnectorSelect(hub), ProfileSelect(hub)])


class ConnectorSelect(OpenSpotEntity, SelectEntity):
    _attr_icon = "mdi:connection"
    _attr_options = list(CONNECTOR_NAMES.values())
    listen = {"connector"}

    def __init__(self, hub: OpenSpotHub) -> None:
        super().__init__(hub, "connector_select")

    def snapshot(self) -> object:
        return self.current_option

    @property
    def current_option(self) -> str | None:
        return CONNECTOR_NAMES.get(self.hub.connector) if self.hub.connector is not None else None

    async def async_select_option(self, option: str) -> None:
        cid = next(k for k, v in CONNECTOR_NAMES.items() if v == option)
        try:
            await self.hub.async_set_connector(cid)
        except OpenSpotError as err:
            raise HomeAssistantError(f"Connector konnte nicht gewechselt werden: {err}") from err


class ProfileSelect(OpenSpotEntity, SelectEntity):
    _attr_icon = "mdi:folder-cog"
    listen = {"profile"}

    def __init__(self, hub: OpenSpotHub) -> None:
        super().__init__(hub, "profile")

    def _label(self, i: int, name: str) -> str:
        return f"{i + 1}" + (f" – {name}" if name else "")

    def snapshot(self) -> object:
        return (tuple(self.options), self.current_option)

    @property
    def options(self) -> list[str]:
        return [self._label(i, n) for i, n in enumerate(self.hub.profiles)] or ["1"]

    @property
    def current_option(self) -> str | None:
        i = self.hub.active_profile
        if i is None or i >= len(self.hub.profiles):
            return None
        return self._label(i, self.hub.profiles[i])

    async def async_select_option(self, option: str) -> None:
        try:
            await self.hub.async_set_profile(self.options.index(option))
        except OpenSpotError as err:
            raise HomeAssistantError(f"Profil konnte nicht gewechselt werden: {err}") from err
