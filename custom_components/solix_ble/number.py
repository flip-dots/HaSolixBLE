"""Number platform."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from SolixBLE import MagGo3in1, SolixBLEDevice

_LOGGER = logging.getLogger(__name__)


if TYPE_CHECKING:
    from . import SolixBLEConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SolixBLEConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the numbers."""

    device = config_entry.runtime_data
    numbers: list[SolixNumberEntity] = []

    # Support for MagGo 3-in-1 display brightness
    if type(device) in [MagGo3in1]:
        numbers.append(
            SolixNumberEntity(
                device,
                "Display Brightness",
                "display_brightness",
                "display_brightness",
                "set_display_brightness",
                20,
                100,
                1,
                PERCENTAGE,
            ),
        )

    async_add_entities(numbers)


class SolixNumberEntity(NumberEntity):
    """Representation of a numeric device setting."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_mode = NumberMode.SLIDER

    def __init__(
        self,
        device: SolixBLEDevice,
        name: str,
        attribute: str,
        state_attribute: str,
        set_function_attribute: str,
        min_value: int,
        max_value: int,
        step: int,
        unit: str | None,
    ) -> None:
        """Initialize the device object. Does not connect.

        :param device: The device API object.
        :param name: Name of the number entity.
        :param attribute: Attribute used in unique ID generation.
        :param state_attribute: Name of property in API object to determine state.
        :param set_function_attribute: Name of function in API object to set value.
        :param min_value: Lowest value allowed.
        :param max_value: Highest value allowed.
        :param step: Step between values.
        :param unit: Unit of the value.
        """
        self._device = device
        self._address = device.address
        self._state_attribute = state_attribute
        self._set_function = getattr(device, set_function_attribute)

        self._attr_name = name
        self._attr_native_min_value = min_value
        self._attr_native_max_value = max_value
        self._attr_native_step = step
        self._attr_native_unit_of_measurement = unit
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
        value = getattr(self._device, self._state_attribute)

        # The API uses -1 for values the device has not reported
        self._attr_native_value = None if value == -1 else value

    def _state_change_callback(self) -> None:
        """Run when device informs of state update. Updates local properties."""
        _LOGGER.debug("Received state notification from device %s", self.name)
        self._update_updatable_attributes()
        self.async_write_ha_state()

    async def async_set_native_value(self, value: float) -> None:
        """Set the value."""
        await self._set_function(int(value))
