"""Select platform."""

from __future__ import annotations

import logging
from enum import Enum
from typing import TYPE_CHECKING

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from SolixBLE import (
    ChargingModeMagGo,
    ClockFormat,
    DisplayLanguageMagGo,
    DisplayTimeout,
    MagGo3in1,
    SolixBLEDevice,
)

_LOGGER = logging.getLogger(__name__)


if TYPE_CHECKING:
    from . import SolixBLEConfigEntry


CHARGING_MODE_MAGGO_OPTIONS = {
    "Daily": ChargingModeMagGo.DAILY,
    "Ice": ChargingModeMagGo.ICE,
    "Sleep": ChargingModeMagGo.SLEEP,
}

DISPLAY_LANGUAGE_MAGGO_OPTIONS = {
    "English": DisplayLanguageMagGo.ENGLISH,
    "German": DisplayLanguageMagGo.GERMAN,
    "French": DisplayLanguageMagGo.FRENCH,
    "Japanese": DisplayLanguageMagGo.JAPANESE,
}

DISPLAY_TIMEOUT_OPTIONS = {
    "30 seconds": DisplayTimeout.S30,
    "1 minute": DisplayTimeout.S60,
    "5 minutes": DisplayTimeout.S300,
    "30 minutes": DisplayTimeout.S1800,
}

CLOCK_FORMAT_OPTIONS = {
    "12-hour": ClockFormat.HOUR_12,
    "24-hour": ClockFormat.HOUR_24,
}


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SolixBLEConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the selects."""

    device = config_entry.runtime_data
    selects: list[SolixSelectEntity] = []

    # Support for MagGo 3-in-1 charging and display settings
    if type(device) in [MagGo3in1]:
        selects.append(
            SolixSelectEntity(
                device,
                "Charging Mode",
                "charging_mode",
                "charging_mode",
                "set_charging_mode",
                CHARGING_MODE_MAGGO_OPTIONS,
            ),
        )
        selects.append(
            SolixSelectEntity(
                device,
                "Display Language",
                "display_language",
                "display_language",
                "set_display_language",
                DISPLAY_LANGUAGE_MAGGO_OPTIONS,
            ),
        )
        selects.append(
            SolixSelectEntity(
                device,
                "Display Timeout",
                "display_timeout",
                "display_timeout",
                "set_display_timeout",
                DISPLAY_TIMEOUT_OPTIONS,
            ),
        )
        selects.append(
            SolixSelectEntity(
                device,
                "Clock Format",
                "clock_format",
                "clock_format",
                "set_clock_format",
                CLOCK_FORMAT_OPTIONS,
            ),
        )

    async_add_entities(selects)


class SolixSelectEntity(SelectEntity):
    """Representation of a device setting with fixed options."""

    _attr_has_entity_name = True
    _attr_name = None

    def __init__(
        self,
        device: SolixBLEDevice,
        name: str,
        attribute: str,
        state_attribute: str,
        set_function_attribute: str,
        options: dict[str, Enum],
    ) -> None:
        """Initialize the device object. Does not connect.

        :param device: The device API object.
        :param name: Name of the select entity.
        :param attribute: Attribute used in unique ID generation.
        :param state_attribute: Name of property in API object to determine state.
        :param set_function_attribute: Name of function in API object to set option.
        :param options: Mapping of option labels to API values.
        """
        self._device = device
        self._address = device.address
        self._state_attribute = state_attribute
        self._set_function = getattr(device, set_function_attribute)
        self._options_to_value = options
        self._value_to_option = {value: label for label, value in options.items()}

        self._attr_name = name
        self._attr_options = list(options)
        self._attr_unique_id = f"{device.address}_{attribute}"
        self._attr_device_info = DeviceInfo(
            name=device.name,
            connections={(CONNECTION_BLUETOOTH, device.address)},
        )
        self._update_updatable_attributes()

    async def async_added_to_hass(self) -> None:
        """Run when this Entity has been added to HA."""
        self._device.add_callback(self._state_change_callback)

    async def async_will_remove_from_hass(self) -> None:
        """Run when entity will be removed from HA."""
        self._device.remove_callback(self._state_change_callback)

    def _update_updatable_attributes(self) -> None:
        """Update this entities updatable attrs from the devices state."""
        self._attr_available = self._device.available
        self._attr_current_option = self._value_to_option.get(
            getattr(self._device, self._state_attribute),
        )

    def _state_change_callback(self) -> None:
        """Run when device informs of state update. Updates local properties."""
        _LOGGER.debug("Received state notification from device %s", self.name)
        self._update_updatable_attributes()
        self.async_write_ha_state()

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        await self._set_function(self._options_to_value[option])
