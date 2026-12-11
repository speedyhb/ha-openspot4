"""SharkRF openSPOT – lokale Push-Integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PASSWORD, EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import OpenSpotClient, OpenSpotError
from .hub import OpenSpotHub

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SELECT,
    Platform.BUTTON,
    Platform.EVENT,
]

type OpenSpotConfigEntry = ConfigEntry[OpenSpotHub]


async def async_setup_entry(hass: HomeAssistant, entry: OpenSpotConfigEntry) -> bool:
    host = entry.data[CONF_HOST]
    probe = OpenSpotClient(async_get_clientsession(hass), host, "")
    try:
        device = await probe.check()
    except OpenSpotError as err:
        raise ConfigEntryNotReady(f"openSPOT {host} unreachable: {err}") from err

    @callback
    def _on_auth_error() -> None:
        entry.async_start_reauth(hass)

    hub = OpenSpotHub(
        hass,
        host,
        entry.data[CONF_PASSWORD],
        device,
        on_auth_error=_on_auth_error,
    )
    entry.runtime_data = hub
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await hub.async_start()

    async def _stop(_event) -> None:
        await hub.async_stop()

    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _stop))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: OpenSpotConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        await entry.runtime_data.async_stop()
    return ok
