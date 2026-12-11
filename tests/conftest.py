"""Fixtures for the Escea Fireplace (NCAPI) tests."""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import replace  # noqa: F401  (re-exported for tests)
from unittest.mock import AsyncMock, MagicMock, patch

from aioescea import FireState, NcapiStatus
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.escea_ncapi.const import DOMAIN

HOST = "192.168.1.60"
SERIAL = "123456"

STATUS = NcapiStatus(
    state=FireState.OFF,
    fan_boost=False,
    flame_effect=False,
    target_temperature=21.0,
    room_temperature=18.5,
    remote_present=True,
    has_errors=False,
    serial=SERIAL,
    fire_type="gas",
    protocol_version="1",
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load the integration from custom_components."""
    return


@pytest.fixture
def status() -> NcapiStatus:
    """Return the fire's state; replace() it in tests for other states."""
    return STATUS


@pytest.fixture
def mock_client(status: NcapiStatus) -> Generator[MagicMock]:
    """Replace the NCAPI client."""
    with patch(
        "custom_components.escea_ncapi.coordinator.EsceaNcapiClient", autospec=True
    ) as cls:
        client = cls.return_value
        client.async_get_status = AsyncMock(return_value=status)
        client.async_set = AsyncMock()
        yield client


@pytest.fixture
def mock_probe(status: NcapiStatus) -> Generator[AsyncMock]:
    """Replace the status read used by the config flow."""
    with patch(
        "custom_components.escea_ncapi.config_flow.EsceaNcapiClient", autospec=True
    ) as cls:
        cls.return_value.async_get_status = AsyncMock(return_value=status)
        yield cls.return_value.async_get_status


@pytest.fixture
def mock_entry() -> MockConfigEntry:
    """Return a config entry for the fire."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=f"Escea fireplace {SERIAL}",
        unique_id=SERIAL,
        data={"host": HOST},
    )
