"""Tests for the climate, sensor and binary sensor entities."""

from unittest.mock import MagicMock

from aioescea import EsceaConnectionError, FireState
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.components.climate import (
    ATTR_HVAC_ACTION,
    ATTR_PRESET_MODE,
    ATTR_PRESET_MODES,
    DOMAIN as CLIMATE_DOMAIN,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_PRESET_MODE,
    SERVICE_SET_TEMPERATURE,
    SERVICE_TURN_ON,
    HVACAction,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .conftest import STATUS, replace

CLIMATE = "climate.escea_fireplace"


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_states(
    hass: HomeAssistant, mock_client: MagicMock, mock_entry: MockConfigEntry
) -> None:
    """An idle fire shows as off, with its room temperature."""
    await _setup(hass, mock_entry)
    state = hass.states.get(CLIMATE)
    assert state.state == HVACMode.OFF
    assert state.attributes["current_temperature"] == 18.5
    assert state.attributes[ATTR_TEMPERATURE] == 21.0
    assert state.attributes[ATTR_PRESET_MODE] == "none"
    assert state.attributes[ATTR_HVAC_ACTION] == HVACAction.OFF
    assert hass.states.get("sensor.escea_fireplace_state").state == "off"
    assert hass.states.get("sensor.escea_fireplace_room_temperature").state == "18.5"
    assert hass.states.get("binary_sensor.escea_fireplace_remote").state == "on"
    assert hass.states.get("binary_sensor.escea_fireplace_errors").state == "off"


@pytest.mark.parametrize(
    "status",
    [replace(STATUS, state=FireState.HEATING, flame_effect=True, remote_present=False)],
)
async def test_heating_without_remote(
    hass: HomeAssistant, mock_client: MagicMock, mock_entry: MockConfigEntry
) -> None:
    """A heating fire shows as heating; a stale room temperature is hidden."""
    await _setup(hass, mock_entry)
    state = hass.states.get(CLIMATE)
    assert state.state == HVACMode.HEAT
    assert state.attributes[ATTR_HVAC_ACTION] == HVACAction.HEATING
    assert state.attributes[ATTR_PRESET_MODE] == "flame_effect"
    assert state.attributes["current_temperature"] is None
    assert (
        hass.states.get("sensor.escea_fireplace_room_temperature").state
        == STATE_UNKNOWN
    )


@pytest.mark.parametrize("status", [replace(STATUS, fire_type="electric")])
async def test_electric_has_no_presets(
    hass: HomeAssistant, mock_client: MagicMock, mock_entry: MockConfigEntry
) -> None:
    """Fan boost and flame effect are gas only."""
    await _setup(hass, mock_entry)
    assert ATTR_PRESET_MODES not in hass.states.get(CLIMATE).attributes


async def test_commands(
    hass: HomeAssistant, mock_client: MagicMock, mock_entry: MockConfigEntry
) -> None:
    """Service calls reach the fire."""
    await _setup(hass, mock_entry)

    await hass.services.async_call(
        CLIMATE_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: CLIMATE}, blocking=True
    )
    mock_client.async_set.assert_awaited_with(on=True)

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: CLIMATE, "hvac_mode": HVACMode.OFF},
        blocking=True,
    )
    mock_client.async_set.assert_awaited_with(on=False)

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_TEMPERATURE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_TEMPERATURE: 22.5},
        blocking=True,
    )
    mock_client.async_set.assert_awaited_with(target_temperature=22.5)

    for preset, expected in (
        ("fan_boost", {"fan_boost": True}),
        ("flame_effect", {"flame_effect": True}),
        ("none", {"fan_boost": False, "flame_effect": False}),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: CLIMATE, ATTR_PRESET_MODE: preset},
            blocking=True,
        )
        mock_client.async_set.assert_awaited_with(**expected)


@pytest.mark.parametrize("status", [replace(STATUS, remote_present=False)])
async def test_turn_on_without_remote(
    hass: HomeAssistant, mock_client: MagicMock, mock_entry: MockConfigEntry
) -> None:
    """Turning on without the remote is refused with a clear error."""
    await _setup(hass, mock_entry)
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            CLIMATE_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: CLIMATE}, blocking=True
        )
    mock_client.async_set.assert_not_awaited()


async def test_command_error(
    hass: HomeAssistant, mock_client: MagicMock, mock_entry: MockConfigEntry
) -> None:
    """A failed command becomes a Home Assistant error."""
    await _setup(hass, mock_entry)
    mock_client.async_set.side_effect = EsceaConnectionError("timeout")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            CLIMATE_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: CLIMATE}, blocking=True
        )


async def test_setup_retry(
    hass: HomeAssistant, mock_client: MagicMock, mock_entry: MockConfigEntry
) -> None:
    """A fire that can't be reached at startup is retried later."""
    mock_client.async_get_status.side_effect = EsceaConnectionError("timeout")
    await _setup(hass, mock_entry)
    assert mock_entry.state is ConfigEntryState.SETUP_RETRY
