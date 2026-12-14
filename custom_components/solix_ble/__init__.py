"""SolixBLE integration."""

import logging
from datetime import timedelta

from homeassistant.components.bluetooth import (
    async_ble_device_from_address,
    async_scanner_count,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.event import async_track_time_interval
from SolixBLE import (
    C300,
    C300DC,
    C800,
    C1000,
    C1000G2,
    F2000,
    F2600,
    F3800,
    F3800Plus,
    Generic,
    MagGo3in1,
    PrimeChargeBase150w,
    PrimeCharger160w,
    PrimeCharger250w,
    PrimePowerBank20k,
    Solarbank2,
    SolixBLEDevice,
    set_timezone,
)

from .const import Models

_LOGGER = logging.getLogger(__name__)

type SolixBLEConfigEntry = ConfigEntry[SolixBLEDevice]

#: How often to request a full status update. These carry settings rather than
#: measurements, so they change rarely and each poll costs a Bluetooth round
#: trip. Live values arrive on their own via streamed telemetry.
STATUS_POLL_INTERVAL = timedelta(minutes=5)


def get_power_station_class(model: Models) -> SolixBLEDevice:
    """Return correct class for power station from model."""

    if model is Models.C300:
        return C300
    elif model is Models.C300DC:
        return C300DC
    elif model is Models.C800:
        return C800
    elif model is Models.C1000:
        return C1000
    elif model is Models.C1000G2:
        return C1000G2
    elif model is Models.F2000:
        return F2000
    elif model is Models.F2600:
        return F2600
    elif model is Models.F3800:
        return F3800
    elif model is Models.F3800PLUS:
        return F3800Plus
    elif model is Models.PRIME_CHARGE_BASE_150:
        return PrimeChargeBase150w
    elif model is Models.PRIME_CHARGER_160:
        return PrimeCharger160w
    elif model is Models.PRIME_CHARGER_250:
        return PrimeCharger250w
    elif model is Models.PRIME_POWER_BANK_20K:
        return PrimePowerBank20k
    elif model is Models.MAGGO_3IN1:
        return MagGo3in1
    elif model is Models.SOLARBANK_2:
        return Solarbank2
    elif model is Models.UNKNOWN:
        return Generic
    else:
        raise NotImplementedError(f"Unexpected model. Got: '{type(model)}'!")


async def async_setup_entry(hass: HomeAssistant, entry: SolixBLEConfigEntry) -> bool:
    """Set up the integration from a config entry."""

    assert entry.unique_id is not None
    address = entry.unique_id.upper()
    model = Models(entry.data["model"])

    ble_device = async_ble_device_from_address(hass, address, connectable=True)

    if ble_device is None:
        count_scanners = async_scanner_count(hass, connectable=True)
        _LOGGER.debug("Count of BLE scanners: %i", count_scanners)

        if count_scanners < 1:
            raise ConfigEntryNotReady(
                "No Bluetooth scanners are available to search for the device."
            )
        raise ConfigEntryNotReady("The device was not found.")

    # The library otherwise has to guess the time zone it sends the device
    # during negotiation, which can fail in a minimal environment (e.g. a
    # container with no /etc/timezone). Home Assistant already knows it.
    set_timezone(hass.config.time_zone)

    DeviceClass = get_power_station_class(model)
    if model is Models.UNKNOWN:
        _LOGGER.warning(
            f"The device '{ble_device.name}' is not supported and values will not be available to Home Assistant! "
            f"However when the integration is in debug mode the raw telemetry data and differences between status "
            f"updates will be printed in the log and this can be used to aid in adding support for new devices."
        )

    device = DeviceClass(ble_device)
    try:
        await device.connect()
    except Exception as e:
        raise ConfigEntryNotReady(
            "Unexpected exception when connecting to device."
        ) from e

    if not device.connected:
        raise ConfigEntryNotReady("Device found but unable to connect.")

    if not device.negotiated:
        raise ConfigEntryNotReady(
            "Device connected but failed to negotiate encryption."
        )

    entry.runtime_data = device

    # Configuration parameters (display and device timeouts, battery limits,
    # brightness, the AC recharging limit) are only carried by the full status
    # response. They are absent from the telemetry the device streams on its
    # own, so without an explicit poll the entities backed by them would stay
    # unknown for as long as the integration is loaded.
    #
    # Poll once during setup so entities have values as soon as they are
    # created, then on a slow interval, since these are settings rather than
    # measurements and each poll is a round trip over Bluetooth.
    if hasattr(device, "get_status_update"):

        async def _poll_status(_now=None) -> None:
            """Request a full status update, tolerating a failed round trip."""
            try:
                await device.get_status_update()
            except Exception:
                _LOGGER.debug(
                    "Status update poll failed for %s", address, exc_info=True
                )

        await _poll_status()
        entry.async_on_unload(
            async_track_time_interval(hass, _poll_status, STATUS_POLL_INTERVAL)
        )

    await hass.config_entries.async_forward_entry_setups(
        entry, [Platform.SENSOR, Platform.SWITCH]
    )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: SolixBLEConfigEntry) -> bool:
    """Unload a config entry."""

    unload_ok_sensor = await hass.config_entries.async_forward_entry_unload(
        entry, Platform.SENSOR
    )
    unload_ok_switch = await hass.config_entries.async_forward_entry_unload(
        entry, Platform.SWITCH
    )

    await entry.runtime_data.disconnect()

    entry.runtime_data = None

    return unload_ok_sensor and unload_ok_switch
