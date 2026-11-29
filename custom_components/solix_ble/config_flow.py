"""Config flow for SolixBLE integration."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Any, override

import probatio
import voluptuous as vol
from homeassistant.components import bluetooth
from homeassistant.components.bluetooth.api import (
    async_ble_device_from_address,
    async_scanner_count,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_MAC, CONF_NAME
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry, selector
from SolixBLE import Generic
from SolixBLE.advertisement import record_from_advertisement
from SolixBLE.const import UUID_IDENTIFIERS

from . import get_power_station_class
from .const import DOMAIN, Models

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


async def validate_input(hass: HomeAssistant, address: str, model: Models) -> None:
    """Validate that we can connect."""

    ble_device = async_ble_device_from_address(hass, address.upper(), connectable=True)

    if ble_device is None:
        count_scanners = async_scanner_count(hass, connectable=True)
        _LOGGER.debug("Count of BLE scanners in HA bt: %i", count_scanners)

        if count_scanners < 1:
            raise ScannerNotAvailable
        raise NotFound

    DeviceClass = get_power_station_class(model)  # noqa: N806
    if DeviceClass is Generic:
        _LOGGER.warning(
            f"The device '{ble_device.name}' is not supported and values will not be available to Home Assistant! "  # noqa: E501
            f"However when the integration is in debug mode the raw telemetry data and differences between status "  # noqa: E501
            f"updates will be printed in the log and this can be used to aid in adding support for new devices.",  # noqa: E501
        )

    device = DeviceClass(ble_device)
    try:
        await device.connect()

        if not device.connected:
            raise CannotConnect

        if not device.negotiated:
            raise CannotNegotiate
    finally:
        await device.disconnect()


class SolixBLEConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for SolixBLE."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._discovered_devices: dict[str, BluetoothServiceInfoBleak] = {}
        self._discovery_info: BluetoothServiceInfoBleak | None = None
        self._cancel_manual_discovery_task: Callable[[], None] | None = None

    def _manual_scan_callback(
        self,
        service_info: BluetoothServiceInfoBleak,
        _: object,
    ) -> None:
        """
        Scan match callback.

        Callback executed by Home Assistant when bluetooth.async_register_callback
        finds a match.
        """

        # Ignore non-Anker devices
        if not any(uuid in service_info.service_uuids for uuid in UUID_IDENTIFIERS):

            # Check to see if the advertisement is an Anker adversisement as
            # a last ditch attempt (some devices don't advertise services properly)
            if not service_info.advertisement:
                _LOGGER.debug(
                    f"Active scan found '{service_info.name}' but it's not an Anker device",
                )
                return

            anker_adv = record_from_advertisement(service_info.advertisement)
            if (
                not anker_adv
                or anker_adv.mac.hex()
                != service_info.address.replace(
                    ":",
                    "",
                ).lower()
            ):
                _LOGGER.debug(
                    f"Active scan found '{service_info.name}' but it's not an Anker device",
                )
                return

            _LOGGER.debug(
                f"Active scan found '{service_info.name}' and the advertisement matches: {anker_adv}",
            )

        # Ignore already discovered devices
        if service_info.address in self._discovered_devices:
            _LOGGER.debug(
                f"Active scan found an already discovered device: {service_info.name}",
            )
            return

        # Ignore already configured devices
        if (
            device_registry.format_mac(service_info.address)
            in self._async_current_ids()
        ):
            _LOGGER.debug(
                f"Active scan found an already configured device: {service_info.name}",
            )
            return

        # Add new Anker devices to discovered list
        _LOGGER.debug(
            f"Found an unconfigured Anker device '{service_info.name}' with info: '{service_info}' and advertisement: {record_from_advertisement(service_info.advertisement)}.",  # noqa: E501
        )
        self._discovered_devices[service_info.address] = service_info

    @override
    def async_remove(self) -> None:
        """Clean up resources when the config flow exits."""
        if self._cancel_manual_discovery_task is not None:
            self._cancel_manual_discovery_task()

    @override
    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Handle the user step to pick discovered device if discovery not used."""
        errors: dict[str, str] = {}

        # If user has selected device
        if user_input is not None:
            unique_id = device_registry.format_mac(user_input[CONF_MAC])
            # Don't raise on progress because there may be discovery flows
            await self.async_set_unique_id(unique_id, raise_on_progress=False)
            # Guard against the user selecting a device which has been configured by
            # another flow.
            self._abort_if_unique_id_configured()
            self._discovery_info = self._discovered_devices[user_input[CONF_MAC]]
            return await self.async_step_confirm()

        # If we are scanning get rid of the old one
        if self._cancel_manual_discovery_task is not None:
            self._cancel_manual_discovery_task()

        # Start active scanning
        _LOGGER.debug("Performing active scan for devices...")
        self._cancel_manual_discovery_task = bluetooth.async_register_callback(
            self.hass,
            self._manual_scan_callback,
            {"connectable": True},
            bluetooth.BluetoothScanningMode.ACTIVE,
        )
        await asyncio.sleep(10)
        _LOGGER.debug("Finished active scan for devices")

        # Stop scanning
        if self._cancel_manual_discovery_task is not None:
            self._cancel_manual_discovery_task()
            self._cancel_manual_discovery_task = None

        # Check results
        if not self._discovered_devices:
            return self.async_abort(reason="no_devices_found")

        data_schema = probatio.Schema(
            {
                probatio.Required(CONF_MAC): probatio.In(
                    {
                        service_info.address: (
                            f"{service_info.name} ({service_info.address})"
                        )
                        for service_info in self._discovered_devices.values()
                    },
                ),
            },
        )
        return self.async_show_form(
            step_id="user",
            data_schema=data_schema,  # type: ignore[arg-type]
            errors=errors,
        )

    async def async_step_bluetooth(
        self,
        discovery_info: bluetooth.BluetoothServiceInfoBleak,
    ) -> ConfigFlowResult:
        """Handle a flow initialized by the home assistant scanner."""

        _LOGGER.debug(
            "HA found Solix device %s. Will show in UI but not auto connect",
            discovery_info.name,
        )

        unique_id = device_registry.format_mac(discovery_info.address)
        await self.async_set_unique_id(unique_id)
        self._abort_if_unique_id_configured()

        name = f"{discovery_info.name} ({discovery_info.address})"
        self.context.update({"title_placeholders": {CONF_NAME: name}})

        self._discovery_info = discovery_info

        return await self.async_step_confirm()

    async def async_step_confirm(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Confirm a single device."""

        assert self._discovery_info is not None  # noqa: S101
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                unique_id = device_registry.format_mac(self._discovery_info.address)
                await self.async_set_unique_id(unique_id, raise_on_progress=False)
                self._abort_if_unique_id_configured()
                model = Models(user_input["device_model"])
                await validate_input(self.hass, unique_id, model)

            except CannotConnect:
                errors["base"] = "cannot_connect"
            except CannotNegotiate:
                errors["base"] = "cannot_negotiate"
            except ScannerNotAvailable:
                errors["base"] = "no_scanners"
            except NotFound:
                errors["base"] = "not_found"
            except Exception:
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=self._discovery_info.name,
                    data={"model": model.value},
                )

        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema(
                {
                    vol.Required("device_model"): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=[model.value for model in Models],
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        ),
                    ),
                },
            ),
            errors=errors,
            description_placeholders={
                CONF_NAME: self._discovery_info.name,
                CONF_MAC: self._discovery_info.address,
            },
        )


class CannotConnect(HomeAssistantError):  # noqa: N818
    """Error to indicate we cannot connect."""


class CannotNegotiate(HomeAssistantError):  # noqa: N818
    """Error to indicate we failed to negotiate encryption schemes."""


class ScannerNotAvailable(HomeAssistantError):  # noqa: N818
    """Error to indicate no bluetooth scanners are available."""


class NotFound(HomeAssistantError):  # noqa: N818
    """Error to indicate the device could not be found."""
