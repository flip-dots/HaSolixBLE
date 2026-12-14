"""Switch platform."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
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
    PortStatus,
    PrimeCharger160w,
    PrimeCharger250w,
    SolixBLEDevice,
)

_LOGGER = logging.getLogger(__name__)


if TYPE_CHECKING:
    from . import SolixBLEConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SolixBLEConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the switches."""

    device = config_entry.runtime_data
    switches: list[SolixSwitchEntity] = []

    # Support for AC output switch with status
    if type(device) in [C300, C800, C1000, C1000G2, F2600, F3800, F3800Plus]:
        switches.append(
            SolixSwitchEntity(
                device,
                "AC Output",
                "ac_output",
                "ac_output",
                "turn_ac_on",
                "turn_ac_off",
            )
        )

    # Support for AC output switch without status
    if type(device) in [F2000]:
        switches.append(
            SolixSwitchEntity(
                device,
                "AC Output",
                "ac_output",
                None,
                "turn_ac_on",
                "turn_ac_off",
            ),
        )

    # Support for DC output switch with status
    if type(device) in [C300, C300DC, C1000, C1000G2, F2600, F3800, F3800Plus]:
        switches.append(
            SolixSwitchEntity(
                device,
                "DC Output",
                "dc_output",
                "dc_output",
                "turn_dc_on",
                "turn_dc_off",
            ),
        )

    # Support for DC output switch without status
    if type(device) in [C800, F2000]:
        switches.append(
            SolixSwitchEntity(
                device,
                "DC Output",
                "dc_output",
                None,
                "turn_dc_on",
                "turn_dc_off",
            ),
        )

    # Support for display on/off switch without status
    if type(device) in [C300, C800, C1000, F2000, F2600]:
        switches.append(
            SolixSwitchEntity(
                device,
                "Display",
                "display_on_off",
                None,
                "turn_display_on",
                "turn_display_off",
            ),
        )

    # Support for display on/off switch with status
    if type(device) in [F3800Plus]:
        switches.append(
            SolixSwitchEntity(
                device,
                "Display",
                "display_on_off",
                "display_on",
                "turn_display_on",
                "turn_display_off",
            ),
        )

    # Support for light switch. The F3800 Plus light has no brightness levels,
    # so it is a plain switch rather than a light entity.
    if type(device) in [F3800Plus]:
        switches.append(
            SolixSwitchEntity(
                device,
                "Light",
                "light",
                "light",
                "turn_light_on",
                "turn_light_off",
            ),
        )

    # Support for the generator charging switch.
    #
    # The device does not report this switch back, so the state is derived
    # from whether power at the generator input is being accepted. That is
    # only observable while an upstream supply is delivering; with nothing
    # present the state reads unknown rather than guessing. Pair it with the
    # Generator Input Status sensor, which tells "refused" apart from
    # "nothing there" and so catches an upstream supply that failed to close.
    if type(device) in [F3800Plus]:
        switches.append(
            SolixSwitchEntity(
                device,
                "Generator Charging",
                "generator_charging",
                "generator_charging",
                "turn_generator_charging_on",
                "turn_generator_charging_off",
            ),
        )

    # Support for the output port memory switch
    if type(device) in [F3800Plus]:
        switches.append(
            SolixSwitchEntity(
                device,
                "Output Port Memory",
                "output_port_memory",
                "output_port_memory",
                "turn_output_port_memory_on",
                "turn_output_port_memory_off",
            ),
        )

    # Support for car charger output power saving mode
    if type(device) in [F3800Plus]:
        switches.append(
            SolixSwitchEntity(
                device,
                "Car Charger Power Saving",
                "car_charger_power_saving",
                "car_charger_power_saving",
                "turn_car_charger_power_saving_on",
                "turn_car_charger_power_saving_off",
            ),
        )

    # Support for smart AC output mode
    if type(device) in [F3800Plus]:
        switches.append(
            SolixSwitchEntity(
                device,
                "Smart AC Output",
                "smart_ac_output",
                "smart_ac_output",
                "turn_smart_ac_output_on",
                "turn_smart_ac_output_off",
            ),
        )

    # Support for controlling USB Port C1
    if type(device) in [PrimeCharger160w, PrimeCharger250w]:
        switches.append(
            SolixSwitchEntity(
                device,
                "USB Port C1",
                "usb_port_c1",
                "usb_port_c1",
                "turn_usb_c1_on",
                "turn_usb_c1_off",
            ),
        )

    # Support for controlling USB Port C2
    if type(device) in [PrimeCharger160w, PrimeCharger250w]:
        switches.append(
            SolixSwitchEntity(
                device,
                "USB Port C2",
                "usb_port_c2",
                "usb_port_c2",
                "turn_usb_c2_on",
                "turn_usb_c2_off",
            ),
        )

    # Support for controlling USB Port C3
    if type(device) in [PrimeCharger160w, PrimeCharger250w]:
        switches.append(
            SolixSwitchEntity(
                device,
                "USB Port C3",
                "usb_port_c3",
                "usb_port_c3",
                "turn_usb_c3_on",
                "turn_usb_c3_off",
            ),
        )

    # Support for controlling USB Port C4
    if type(device) in [PrimeCharger250w]:
        switches.append(
            SolixSwitchEntity(
                device,
                "USB Port C4",
                "usb_port_c4",
                "usb_port_c4",
                "turn_usb_c4_on",
                "turn_usb_c4_off",
            ),
        )

    # Support for controlling combined USB Port A1 and A2 w/o status
    if type(device) in [PrimeCharger250w]:
        switches.append(
            SolixSwitchEntity(
                device,
                "USB Port A1/A2",
                "usb_port_a1_a2",
                None,
                "turn_usb_a1_a2_on",
                "turn_usb_a1_a2_off",
            ),
        )

    async_add_entities(switches)


class SolixSwitchEntity(SwitchEntity):
    """Representation of a device."""

    _attr_has_entity_name = True
    _attr_name = None

    def __init__(
        self,
        device: SolixBLEDevice,
        name: str,
        attribute: str,
        state_attribute: str | None,
        on_function_attribute: str,
        off_function_attribute: str,
    ) -> None:
        """Initialize the device object. Does not connect.

        :param device: The device API object.
        :param name: Name of the switch entity.
        :param attribute: Attribute used in unique ID generation.
        :param state_attribute: Name of function in API object to determine state.
        :param on_function_attribute: Name of function in API object to turn switch on.
        :param off_function_attribute: Name of function in API object to turn switch off.
        """
        self._device = device
        self._address = device.address
        self._state_attribute = state_attribute
        self._on_function = getattr(device, on_function_attribute)
        self._off_function = getattr(device, off_function_attribute)

        self._attr_name = name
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

        if self._state_attribute is not None:
            state = getattr(self._device, self._state_attribute)

            if type(state) is PortStatus:
                if state is PortStatus.UNKNOWN:
                    self._attr_is_on = None
                elif state is PortStatus.NOT_CONNECTED:
                    self._attr_is_on = False
                elif state is PortStatus.OUTPUT:
                    self._attr_is_on = True
                else:
                    raise RuntimeError(
                        f"Unexpected port status '{state}' with type '{type(state)}'!"
                    )
            else:
                self._attr_is_on = state

    def _state_change_callback(self) -> None:
        """Run when device informs of state update. Updates local properties."""
        _LOGGER.debug("Received state notification from device %s", self.name)
        self._update_updatable_attributes()
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs):
        """Turn the entity on."""
        await self._on_function()
        await self._refresh_status()

    async def async_turn_off(self, **kwargs):
        """Turn the entity on."""
        await self._off_function()
        await self._refresh_status()

    async def _refresh_status(self) -> None:
        """Request a full status update, if this device supports one.

        Some switches are backed by configuration parameters that the device
        only reports in a status response, not in the telemetry it streams on
        its own. Without this the entity would keep showing its previous state
        until the next scheduled poll, which makes a toggle look like it did
        nothing.
        """
        get_status_update = getattr(self._device, "get_status_update", None)
        if get_status_update is None:
            return
        try:
            await get_status_update()
        except Exception:
            _LOGGER.debug(
                "Status refresh after switching %s failed", self.name, exc_info=True
            )
