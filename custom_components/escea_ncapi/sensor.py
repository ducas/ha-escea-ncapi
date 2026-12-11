"""Sensors for an Escea fire."""

from __future__ import annotations

from aioescea import FireState

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import EsceaConfigEntry, EsceaCoordinator
from .entity import EsceaEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EsceaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [EsceaStateSensor(coordinator), EsceaRoomTemperatureSensor(coordinator)]
    )


class EsceaStateSensor(EsceaEntity, SensorEntity):
    """What the fire is doing: starting, igniting, heating and so on."""

    _attr_translation_key = "fire_state"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [state.value for state in FireState]

    def __init__(self, coordinator: EsceaCoordinator) -> None:
        """Set up the sensor."""
        super().__init__(coordinator, "fire_state")

    @property
    def native_value(self) -> str:
        """Return the fire's state."""
        return self.coordinator.data.state.value


class EsceaRoomTemperatureSensor(EsceaEntity, SensorEntity):
    """The room temperature measured by the fire's remote."""

    _attr_translation_key = "room_temperature"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def __init__(self, coordinator: EsceaCoordinator) -> None:
        """Set up the sensor."""
        super().__init__(coordinator, "room_temperature")

    @property
    def native_value(self) -> float | None:
        """Return the room temperature, unless the remote has gone quiet."""
        data = self.coordinator.data
        return data.room_temperature if data.remote_present else None
