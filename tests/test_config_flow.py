"""Test the SolixBLE integration config flow."""

from unittest.mock import AsyncMock, MagicMock, PropertyMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import (
    BluetoothCallback,
    BluetoothCallbackMatcher,
    BluetoothScanningMode,
)
from homeassistant.const import CONF_MAC, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry

from custom_components.solix_ble.const import DOMAIN

from . import (
    MOCK_C300_DETAILS,
    MOCK_C300DC_DETAILS,
    MOCK_C300X_DETAILS,
    MOCK_C800_DETAILS,
    MOCK_C1000_DETAILS,
    MOCK_C1000G2_DETAILS,
    MOCK_C1000X_DETAILS,
    MOCK_F2000_DETAILS,
    MOCK_F2600_DETAILS,
    MOCK_F3800_DETAILS,
    MOCK_MAGGO_3IN1_DETAILS,
    MOCK_PRIME_160_DETAILS,
    MOCK_PRIME_250_DETAILS,
    MOCK_PRIME_POWER_BANK_20K_DETAILS,
    MOCK_SOLAR_BANK_2_DETAILS,
    MOCK_UNKNOWN_DETAILS,
    NOT_SOLIX_BLE_DISCOVERY_INFO,
    BLEDevice,
    MockDeviceDetails,
)
from .conftest import MockConfigEntry


@pytest.mark.parametrize(
    "mock_device_details",
    [
        MOCK_C300_DETAILS,
        MOCK_C300X_DETAILS,
        MOCK_C300DC_DETAILS,
        MOCK_C800_DETAILS,
        MOCK_C1000_DETAILS,
        MOCK_C1000X_DETAILS,
        MOCK_C1000G2_DETAILS,
        MOCK_F2000_DETAILS,
        MOCK_F2600_DETAILS,
        MOCK_F3800_DETAILS,
        MOCK_PRIME_160_DETAILS,
        MOCK_PRIME_250_DETAILS,
        MOCK_PRIME_POWER_BANK_20K_DETAILS,
        MOCK_MAGGO_3IN1_DETAILS,
        MOCK_SOLAR_BANK_2_DETAILS,
        MOCK_UNKNOWN_DETAILS,
    ],
    ids=[
        "c300",
        "c300x",
        "c300dc",
        "c800",
        "c1000",
        "c1000x",
        "c1000g2",
        "f2000",
        "f2600",
        "f3800",
        "prime_160w",
        "prime_250w",
        "prime_power_bank_20k",
        "maggo_3in1",
        "solar_bank_2",
        "unknown",
    ],
)
async def test_bluetooth_form(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_device_details: MockDeviceDetails,
) -> None:
    """Test bluetooth discovery form."""

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_BLUETOOTH},
        data=mock_device_details.get_service_info(),
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "confirm"
    assert result["description_placeholders"] == {
        CONF_NAME: mock_device_details.name,
        CONF_MAC: mock_device_details.addr,
    }

    with (
        patch(
            "custom_components.solix_ble.config_flow.async_ble_device_from_address",
            return_value=mock_device_details.get_ble_device(),
        ),
        patch(
            "custom_components.solix_ble.config_flow.async_last_service_info",
            return_value=mock_device_details.get_service_info(),
        ),
        patch(
            "custom_components.solix_ble.config_flow.async_scanner_count",
            return_value=1,
        ),
        patch(
            "SolixBLE.SolixBLEDevice.connect",
            side_effect=[True],
        ),
        patch(
            "SolixBLE.SolixBLEDevice.connected",
            side_effect=[True],
        ),
        patch(
            "SolixBLE.SolixBLEDevice.negotiated",
            side_effect=[True],
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            flow_id=result["flow_id"],
            user_input={"device_model": mock_device_details.model_string},
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == mock_device_details.name
    assert result["result"].unique_id == device_registry.format_mac(
        mock_device_details.addr,
    )
    assert result["result"].data == {"model": mock_device_details.model_class.value}

    assert len(mock_setup_entry.mock_calls) == 1


@pytest.mark.parametrize(
    (
        "mock_device_details",
        "ble_device",
        "scanner_count",
        "connect",
        "connected",
        "negotiated",
        "error",
    ),
    [
        pytest.param(
            MOCK_C300_DETAILS,
            None,
            1,
            True,
            True,
            True,
            "not_found",
            id="not_found",
        ),
        pytest.param(
            MOCK_C300_DETAILS,
            None,
            0,
            True,
            True,
            True,
            "no_scanners",
            id="no_scanners",
        ),
        pytest.param(
            MOCK_C300_DETAILS,
            MOCK_C300_DETAILS.get_ble_device(),
            1,
            Exception("Something bad!"),
            True,
            True,
            "unknown",
            id="connect_exception",
        ),
        pytest.param(
            MOCK_C300_DETAILS,
            MOCK_C300_DETAILS.get_ble_device(),
            1,
            True,
            False,
            True,
            "cannot_connect",
            id="connected_false",
        ),
        pytest.param(
            MOCK_C300_DETAILS,
            MOCK_C300_DETAILS.get_ble_device(),
            1,
            True,
            True,
            False,
            "cannot_negotiate",
            id="negotiated_false",
        ),
    ],
)
async def test_bluetooth_form_error(  # noqa: PLR0913, PLR0917
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_device_details: MockDeviceDetails,
    ble_device: BLEDevice,
    scanner_count: int,
    connect: bool | Exception,  # noqa: FBT001
    connected: bool,  # noqa: FBT001
    negotiated: bool,  # noqa: FBT001
    error: str,
) -> None:
    """Test bluetooth discovery form when the is a problem."""

    # First we test with a problem
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_BLUETOOTH},
        data=mock_device_details.get_service_info(),
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "confirm"
    assert result["description_placeholders"] == {
        CONF_NAME: mock_device_details.name,
        CONF_MAC: mock_device_details.addr,
    }

    with (
        patch(
            "custom_components.solix_ble.config_flow.async_ble_device_from_address",
            return_value=ble_device,
        ),
        patch(
            "custom_components.solix_ble.config_flow.async_last_service_info",
            return_value=mock_device_details.get_service_info(),
        ),
        patch(
            "custom_components.solix_ble.config_flow.async_scanner_count",
            return_value=scanner_count,
        ),
        patch(
            "SolixBLE.SolixBLEDevice.connect",
            side_effect=[connect],
        ),
        patch(
            "SolixBLE.SolixBLEDevice.connected",
            new_callable=PropertyMock,
            return_value=connected,
        ),
        patch(
            "SolixBLE.SolixBLEDevice.negotiated",
            new_callable=PropertyMock,
            return_value=negotiated,
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            flow_id=result["flow_id"],
            user_input={"device_model": mock_device_details.model_string},
        )

        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": error}

    # Then we test when that problem is gone to make sure it still works
    # and nothing wonky has happened to the internal state
    with (
        patch(
            "custom_components.solix_ble.config_flow.async_ble_device_from_address",
            return_value=mock_device_details.get_ble_device(),
        ),
        patch(
            "custom_components.solix_ble.config_flow.async_last_service_info",
            return_value=mock_device_details.get_service_info(),
        ),
        patch(
            "custom_components.solix_ble.config_flow.async_scanner_count",
            return_value=1,
        ),
        patch(
            "SolixBLE.SolixBLEDevice.connect",
            side_effect=[True],
        ),
        patch(
            "SolixBLE.SolixBLEDevice.connected",
            side_effect=[True],
        ),
        patch(
            "SolixBLE.SolixBLEDevice.negotiated",
            side_effect=[True],
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            flow_id=result["flow_id"],
            user_input={"device_model": mock_device_details.model_string},
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == mock_device_details.name
    assert result["result"].unique_id == device_registry.format_mac(
        mock_device_details.addr,
    )
    assert result["result"].data == {"model": mock_device_details.model_class.value}

    assert len(mock_setup_entry.mock_calls) == 1


@pytest.mark.usefixtures("mock_setup_entry")
@pytest.mark.parametrize(
    ("mock_setup_entry", "mock_config_entry", "mock_device_details"),
    [
        pytest.param(None, MOCK_C300_DETAILS, MOCK_C300_DETAILS, id="C300"),
        pytest.param(None, MOCK_C1000_DETAILS, MOCK_C1000_DETAILS, id="C1000"),
        pytest.param(None, MOCK_UNKNOWN_DETAILS, MOCK_UNKNOWN_DETAILS, id="Unknown"),
    ],
    indirect=["mock_config_entry"],
)
async def test_bluetooth_form_exception_already_set_up(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_device_details: MockDeviceDetails,
) -> None:
    """Test bluetooth discovery form is aborted when device is already set up."""

    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_BLUETOOTH},
        data=mock_device_details.get_service_info(),
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize(
    ("mock_config_entry", "mock_device_details"),
    [
        pytest.param(MOCK_C300_DETAILS, MOCK_C1000_DETAILS, id="c300_and_c1000"),
        pytest.param(MOCK_C300_DETAILS, MOCK_UNKNOWN_DETAILS, id="c300_and_unknown"),
        pytest.param(MOCK_C1000_DETAILS, MOCK_UNKNOWN_DETAILS, id="c1000_and_unknown"),
    ],
    indirect=["mock_config_entry"],
)
async def test_bluetooth_form_multiple_set_up(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_device_details: MockDeviceDetails,
) -> None:
    """Test bluetooth discovery form will let us setup multiple distinct devices."""

    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_BLUETOOTH},
        data=mock_device_details.get_service_info(),
    )
    assert (
        result["type"] is FlowResultType.FORM
    ), f"{mock_config_entry} AND {mock_device_details}"
    assert result["step_id"] == "confirm"
    assert result["description_placeholders"] == {
        CONF_NAME: mock_device_details.name,
        CONF_MAC: mock_device_details.addr,
    }


@pytest.mark.usefixtures("fast_sleep")
@pytest.mark.parametrize(
    "mock_device_details",
    [
        MOCK_C300_DETAILS,
        MOCK_C300X_DETAILS,
        MOCK_C300DC_DETAILS,
        MOCK_C800_DETAILS,
        MOCK_C1000_DETAILS,
        MOCK_C1000X_DETAILS,
        MOCK_C1000G2_DETAILS,
        MOCK_F2000_DETAILS,
        MOCK_F2600_DETAILS,
        MOCK_F3800_DETAILS,
        MOCK_PRIME_160_DETAILS,
        MOCK_PRIME_250_DETAILS,
        MOCK_PRIME_POWER_BANK_20K_DETAILS,
        MOCK_MAGGO_3IN1_DETAILS,
        MOCK_SOLAR_BANK_2_DETAILS,
        MOCK_UNKNOWN_DETAILS,
    ],
    ids=[
        "c300",
        "c300x",
        "c300dc",
        "c800",
        "c1000",
        "c1000x",
        "c1000g2",
        "f2000",
        "f2600",
        "f3800",
        "prime_160w",
        "prime_250w",
        "prime_power_bank_20k",
        "maggo_3in1",
        "solar_bank_2",
        "unknown",
    ],
)
async def test_user_form(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_device_details: MockDeviceDetails,
) -> None:
    """
    Test manual setup.

    This tests the manual setup flow which forces an active Bluetooth scan.

    In this test we have two devices detected by scanning with one of them
    not being a Solix device. We expect the Solix device to be shown in the
    drop down selector and select it an expect it to be setup correctly.
    """

    # Mock cancel task returned by bluetooth.async_register_callback which should
    # be called to stop scanning
    cancel_discovery_mock = MagicMock()

    def _register_side_effect(
        _hass: HomeAssistant,
        callback: BluetoothCallback,
        _matcher: BluetoothCallbackMatcher,
        _mode: BluetoothScanningMode,
    ) -> MagicMock:
        """
        Mock of bluetooth.async_register_callback.

        Function that is called when the mock async_register_callback is executed
        which runs the registered callback with the devices our mock
        bluetooth.async_register_callback found.
        """
        for service_info in [
            mock_device_details.get_service_info(),
            NOT_SOLIX_BLE_DISCOVERY_INFO,
        ]:
            callback(service_info, bluetooth.BluetoothChange.ADVERTISEMENT)
        return cancel_discovery_mock

    with patch(
        "custom_components.solix_ble.config_flow.bluetooth.async_register_callback",
        side_effect=_register_side_effect,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": config_entries.SOURCE_USER},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "user"
        assert result["data_schema"]
        assert result["data_schema"].schema[CONF_MAC].container == {
            mock_device_details.addr: (
                f"{mock_device_details.name} ({mock_device_details.addr})"
            ),
        }
        cancel_discovery_mock.assert_called_once()

    result = await hass.config_entries.flow.async_configure(
        flow_id=result["flow_id"],
        user_input={CONF_MAC: mock_device_details.addr},
    )

    with (
        patch(
            "custom_components.solix_ble.config_flow.async_ble_device_from_address",
            return_value=mock_device_details.get_ble_device(),
        ),
        patch(
            "custom_components.solix_ble.config_flow.async_last_service_info",
            return_value=mock_device_details.get_service_info(),
        ),
        patch(
            "custom_components.solix_ble.config_flow.async_scanner_count",
            return_value=1,
        ),
        patch(
            "SolixBLE.SolixBLEDevice.connect",
            side_effect=[True],
        ),
        patch(
            "SolixBLE.SolixBLEDevice.connected",
            side_effect=[True],
        ),
        patch(
            "SolixBLE.SolixBLEDevice.negotiated",
            side_effect=[True],
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            flow_id=result["flow_id"],
            user_input={"device_model": mock_device_details.model_string},
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == mock_device_details.name
    assert result["result"].unique_id == device_registry.format_mac(
        mock_device_details.addr,
    )
    assert result["result"].data == {"model": mock_device_details.model_class.value}

    assert len(mock_setup_entry.mock_calls) == 1
