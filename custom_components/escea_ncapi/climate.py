"""Climate entity for an Escea fire."""

from __future__ import annotations

from typing import Any

from aioescea import NCAPI_MAX_TEMPERATURE, NCAPI_MIN_TEMPERATURE, EsceaError, FireState

from homeassistant.components.climate import (
    PRESET_NONE,
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, PRESET_FAN_BOOST, PRESET_FLAME_EFFECT
from .coordinator import EsceaConfigEntry, EsceaCoordinator
from .entity import EsceaEntity

PARALLEL_UPDATES = 1

HEATING_STATES = {
    FireState.STARTING,
    FireState.RETRYING,
    FireState.IGNITING,
    FireState.HEATING,
    FireState.BURN_OFF,
    FireState.GAS_ADJUST,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EsceaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the climate entity."""
    async_add_entities([EsceaClimate(entry.runtime_data)])


class EsceaClimate(EsceaEntity, ClimateEntity):
    """The fire as a heater."""

    _attr_name = None
    _attr_translation_key = "fireplace"
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_min_temp = NCAPI_MIN_TEMPERATURE
    _attr_max_temp = NCAPI_MAX_TEMPERATURE
    _attr_target_temperature_step = 0.5

    def __init__(self, coordinator: EsceaCoordinator) -> None:
        """Set up the entity."""
        super().__init__(coordinator, "climate")
        features = (
            ClimateEntityFeature.TARGET_TEMPERATURE
            | ClimateEntityFeature.TURN_ON
            | ClimateEntityFeature.TURN_OFF
        )
        # Fan boost and flame effect only exist on gas fires.
        if coordinator.data.is_gas:
            features |= ClimateEntityFeature.PRESET_MODE
            self._attr_preset_modes = [
                PRESET_NONE,
                PRESET_FAN_BOOST,
                PRESET_FLAME_EFFECT,
            ]
        self._attr_supported_features = features

    @property
    def hvac_mode(self) -> HVACMode:
        """Return heat while the fire is running."""
        return HVACMode.HEAT if self.coordinator.data.is_on else HVACMode.OFF

    @property
    def hvac_action(self) -> HVACAction:
        """Return what the fire is doing right now."""
        state = self.coordinator.data.state
        if state in HEATING_STATES:
            return HVACAction.HEATING
        if state is FireState.PILOT_ONLY:
            return HVACAction.IDLE
        return HVACAction.OFF

    @property
    def current_temperature(self) -> float | None:
        """Return the room temperature, unless the remote has gone quiet."""
        data = self.coordinator.data
        return data.room_temperature if data.remote_present else None

    @property
    def target_temperature(self) -> float:
        """Return the target temperature."""
        return self.coordinator.data.target_temperature

    @property
    def preset_mode(self) -> str | None:
        """Return fan boost, flame effect or none."""
        data = self.coordinator.data
        if not data.is_gas:
            return None
        if data.fan_boost:
            return PRESET_FAN_BOOST
        if data.flame_effect:
            return PRESET_FLAME_EFFECT
        return PRESET_NONE

    async def _async_send(self, **changes: Any) -> None:
        try:
            await self.coordinator.client.async_set(**changes)
        except EsceaError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        await self.coordinator.async_request_refresh()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Turn the fire on or off."""
        if hvac_mode is HVACMode.OFF:
            await self._async_send(on=False)
            return
        # The fire refuses to start without its remote, so say why up front.
        if not self.coordinator.data.remote_present:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="remote_missing"
            )
        await self._async_send(on=True)

    async def async_turn_on(self) -> None:
        """Light the fire."""
        await self.async_set_hvac_mode(HVACMode.HEAT)

    async def async_turn_off(self) -> None:
        """Turn the fire off."""
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set the target temperature, and turn on if asked to."""
        if (hvac_mode := kwargs.get("hvac_mode")) is not None:
            await self.async_set_hvac_mode(hvac_mode)
        if (temperature := kwargs.get(ATTR_TEMPERATURE)) is not None:
            await self._async_send(target_temperature=temperature)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Switch between fan boost, flame effect and normal."""
        if preset_mode == PRESET_FAN_BOOST:
            await self._async_send(fan_boost=True)
        elif preset_mode == PRESET_FLAME_EFFECT:
            await self._async_send(flame_effect=True)
        else:
            await self._async_send(fan_boost=False, flame_effect=False)
