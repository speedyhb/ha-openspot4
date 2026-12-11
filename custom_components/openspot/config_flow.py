"""Einrichtung über die HA-Oberfläche."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import OpenSpotAuthError, OpenSpotClient, OpenSpotError
from .const import DOMAIN

PASSWORD_FIELD = TextSelector(type=TextSelectorConfig(type=TextSelectorType.PASSWORD))


class OpenSpotConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _validate(self, host: str, password: str) -> tuple[dict | None, str | None]:
        client = OpenSpotClient(async_get_clientsession(self.hass), host, password)
        try:
            device = await client.check()
            await client.login()
        except OpenSpotAuthError:
            return None, "invalid_auth"
        except OpenSpotError:
            return None, "cannot_connect"
        return device, None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            password = user_input.get(CONF_PASSWORD) or ""
            device, err = await self._validate(host, password)
            if err:
                errors["base"] = err
            else:
                await self.async_set_unique_id(device.get("uid") or host)
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                hw = str(device.get("hwver", "")).capitalize()
                return self.async_create_entry(
                    title=f"{device.get('hostname', 'openSPOT')} {hw}".strip(),
                    data={CONF_HOST: host, CONF_PASSWORD: password},
                )
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=(user_input or {}).get(CONF_HOST, "")): str,
                vol.Optional(CONF_PASSWORD, default=""): PASSWORD_FIELD,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            password = user_input.get(CONF_PASSWORD) or ""
            _, err = await self._validate(entry.data[CONF_HOST], password)
            if err:
                errors["base"] = err
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: password}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Optional(CONF_PASSWORD, default=""): PASSWORD_FIELD}),
            errors=errors,
        )
