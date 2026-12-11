"""Config flow for the Escea Fireplace (NCAPI) integration."""

from __future__ import annotations

import logging
from typing import Any

from aioescea import EsceaConnectionError, EsceaError, EsceaNcapiClient
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

SCHEMA = vol.Schema({vol.Required(CONF_HOST): str})


class EsceaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a Generation 3 Escea fire by its IP address."""

    VERSION = 1
    _last_error = ""

    async def _probe(self, host: str, errors: dict[str, str]) -> str | None:
        """Return the fire's serial number, or None and fill in errors."""
        client = EsceaNcapiClient(async_get_clientsession(self.hass), host)
        try:
            status = await client.async_get_status()
        except EsceaConnectionError as err:
            _LOGGER.warning("Couldn't reach the fire at %s: %s", host, err)
            errors["base"] = "cannot_connect"
            self._last_error = str(err)
        except EsceaError as err:
            _LOGGER.warning("The fire at %s gave an unexpected answer: %r", host, err)
            errors["base"] = "invalid_response"
            self._last_error = str(err)
        else:
            return status.serial
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the fire's IP address."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            if (serial := await self._probe(host, errors)) is not None:
                await self.async_set_unique_id(serial or host)
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                return self.async_create_entry(
                    title=f"Escea fireplace {serial}".strip(),
                    data={CONF_HOST: host},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(SCHEMA, user_input),
            errors=errors,
            description_placeholders={"error": self._last_error},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the fire's IP address."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            if (serial := await self._probe(host, errors)) is not None:
                await self.async_set_unique_id(serial or host)
                self._abort_if_unique_id_mismatch(reason="wrong_fire")
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_HOST: host}
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                SCHEMA, user_input or entry.data
            ),
            errors=errors,
            description_placeholders={"error": self._last_error},
        )
