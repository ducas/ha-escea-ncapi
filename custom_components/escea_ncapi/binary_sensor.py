"""Binary sensors for an Escea fire."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from aioescea import NcapiStatus

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import EsceaConfigEntry, EsceaCoordinator
from .entity import EsceaEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class EsceaBinarySensorDescription(BinarySensorEntityDescription):
    """Describes a binary sensor."""

    value_fn: Callable[[NcapiStatus], bool]


DESCRIPTIONS = (
    EsceaBinarySensorDescription(
        key="remote_present",
        translation_key="remote_present",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.remote_present,
    ),
    EsceaBinarySensorDescription(
        key="errors",
        translation_key="errors",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.has_errors or data.state.value == "error",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EsceaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the binary sensors."""
    async_add_entities(
        EsceaBinarySensor(entry.runtime_data, description)
        for description in DESCRIPTIONS
    )


class EsceaBinarySensor(EsceaEntity, BinarySensorEntity):
    """A yes/no fact about the fire."""

    entity_description: EsceaBinarySensorDescription

    def __init__(
        self,
        coordinator: EsceaCoordinator,
        description: EsceaBinarySensorDescription,
    ) -> None:
        """Set up the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        """Return the sensor's value."""
        return self.entity_description.value_fn(self.coordinator.data)
