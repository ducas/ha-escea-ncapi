"""Polls a Generation 3 Escea fire over NCAPI."""

from __future__ import annotations

import logging

from aioescea import EsceaError, EsceaNcapiClient, NcapiStatus

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type EsceaConfigEntry = ConfigEntry[EsceaCoordinator]


class EsceaCoordinator(DataUpdateCoordinator[NcapiStatus]):
    """Reads the fire's state on a fixed interval."""

    config_entry: EsceaConfigEntry

    def __init__(self, hass: HomeAssistant, entry: EsceaConfigEntry) -> None:
        """Set up the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.client = EsceaNcapiClient(
            async_get_clientsession(hass), entry.data[CONF_HOST]
        )

    async def _async_update_data(self) -> NcapiStatus:
        try:
            return await self.client.async_get_status()
        except EsceaError as err:
            raise UpdateFailed(f"Couldn't read the fire: {err}") from err
