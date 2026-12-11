"""Tests for the config flow."""

from unittest.mock import AsyncMock

from aioescea import EsceaConnectionError, EsceaProtocolError
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.escea_ncapi.const import DOMAIN

from .conftest import HOST, SERIAL, STATUS, replace


async def test_user_flow(
    hass: HomeAssistant, mock_probe: AsyncMock, mock_client
) -> None:
    """A fire that answers is added."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: f" {HOST} "}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_HOST: HOST}
    assert result["result"].unique_id == SERIAL


@pytest.mark.parametrize(
    ("error", "key"),
    [
        (EsceaConnectionError("timed out"), "cannot_connect"),
        (EsceaProtocolError("unexpected NCAPI state"), "invalid_response"),
    ],
)
async def test_user_flow_errors(
    hass: HomeAssistant, mock_probe: AsyncMock, mock_client, error, key
) -> None:
    """A fire that doesn't answer properly shows why, and the user can retry."""
    mock_probe.side_effect = error
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: HOST}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": key}
    assert result["description_placeholders"] == {"error": str(error)}

    mock_probe.side_effect = None
    mock_probe.return_value = STATUS
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: HOST}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_already_configured(
    hass: HomeAssistant, mock_probe: AsyncMock, mock_entry: MockConfigEntry
) -> None:
    """Adding the same fire again updates its address instead."""
    mock_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.168.1.99"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert mock_entry.data[CONF_HOST] == "192.168.1.99"


async def test_reconfigure(
    hass: HomeAssistant,
    mock_probe: AsyncMock,
    mock_client,
    mock_entry: MockConfigEntry,
) -> None:
    """The address can be changed."""
    mock_entry.add_to_hass(hass)
    result = await mock_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.168.1.99"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_entry.data[CONF_HOST] == "192.168.1.99"


async def test_reconfigure_wrong_fire(
    hass: HomeAssistant, mock_probe: AsyncMock, mock_entry: MockConfigEntry
) -> None:
    """Another fire at the new address is refused."""
    mock_entry.add_to_hass(hass)
    mock_probe.return_value = replace(STATUS, serial="999999")
    result = await mock_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.168.1.99"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "wrong_fire"
    assert mock_entry.data[CONF_HOST] == HOST
