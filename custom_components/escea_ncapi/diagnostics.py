"""Diagnostics for the Escea Fireplace (NCAPI) integration."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import EsceaConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: EsceaConfigEntry
) -> dict[str, Any]:
    """Return the entry's settings and the fire's last state."""
    return {
        "entry": dict(entry.data),
        "status": asdict(entry.runtime_data.data),
    }
