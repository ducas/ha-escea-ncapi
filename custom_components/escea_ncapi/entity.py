"""Base entity for the Escea Fireplace (NCAPI) integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import EsceaCoordinator


class EsceaEntity(CoordinatorEntity[EsceaCoordinator]):
    """An entity belonging to one fire."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: EsceaCoordinator, key: str) -> None:
        """Set up the entity."""
        super().__init__(coordinator)
        serial = coordinator.config_entry.unique_id
        self._attr_unique_id = f"{serial}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(serial))},
            manufacturer=MANUFACTURER,
            name="Escea fireplace",
            serial_number=serial,
            sw_version=f"NCAPI {coordinator.data.protocol_version}",
        )
