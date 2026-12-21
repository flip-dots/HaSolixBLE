"""Test numbers for SolixBLE integration."""

from collections.abc import Generator
from unittest.mock import PropertyMock, patch

import pytest
from homeassistant.components.number import (
    ATTR_MAX,
    ATTR_MIN,
    ATTR_VALUE,
    SERVICE_SET_VALUE,
)
from homeassistant.components.number import DOMAIN as NUMBER_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from SolixBLE import SolixBLEDevice

from custom_components.solix_ble.const import DOMAIN

from . import MOCK_MAGGO_3IN1_DETAILS, MockDeviceDetails


@pytest.fixture
def connected_device(
    mock_device_details: MockDeviceDetails, class_name: str
) -> Generator:
    """Patch the device so that it appears connected, yields the device object."""
    devices: list[SolixBLEDevice] = []

    async def connect(self: SolixBLEDevice) -> bool:
        devices.append(self)
        return True

    with (
        patch(
            "custom_components.solix_ble.async_ble_device_from_address",
            return_value=mock_device_details.get_ble_device(),
        ),
        patch("custom_components.solix_ble.async_scanner_count", return_value=1),
        patch(f"SolixBLE.{class_name}.connect", autospec=True, side_effect=connect),
        patch(f"SolixBLE.{class_name}.connected", return_value=True),
        patch(f"SolixBLE.{class_name}.negotiated", return_value=True),
        patch("SolixBLE.SolixBLEDevice.available", return_value=True),
    ):
        yield devices


@pytest.mark.parametrize(
    "mock_config_entry,mock_device_details,class_name,attribute,set_attribute,limits,value",
    [
        pytest.param(
            MOCK_MAGGO_3IN1_DETAILS,
            MOCK_MAGGO_3IN1_DETAILS,
            "MagGo3in1",
            "display_brightness",
            "set_display_brightness",
            (20, 100),
            60,
            id="maggo_3in1_display_brightness",
        ),
    ],
    indirect=["mock_config_entry"],
)
async def test_number_entities(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    connected_device: list[SolixBLEDevice],
    class_name: str,
    attribute: str,
    set_attribute: str,
    limits: tuple[int, int],
    value: int,
) -> None:
    """Test that the value can be set and is shown when reported."""
    name = mock_config_entry.title.lower().replace(" ", "_")
    entity_id = f"number.{name}_{attribute}"

    with (
        patch(
            f"SolixBLE.{class_name}.{attribute}",
            new_callable=PropertyMock,
            return_value=-1,
        ) as mock_state,
        patch(f"SolixBLE.{class_name}.{set_attribute}") as mock_set,
    ):
        mock_config_entry.add_to_hass(hass)
        assert await async_setup_component(hass, DOMAIN, {}) is True
        await hass.async_block_till_done()

        state = hass.states.get(entity_id)
        assert state.state == STATE_UNKNOWN
        assert (state.attributes[ATTR_MIN], state.attributes[ATTR_MAX]) == limits

        await hass.services.async_call(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: value},
            blocking=True,
        )
        mock_set.assert_called_once_with(value)

        # The state only changes once the device reports it
        mock_state.return_value = value
        connected_device[0]._run_state_changed_callbacks()
        await hass.async_block_till_done()
        assert hass.states.get(entity_id).state == str(value)
