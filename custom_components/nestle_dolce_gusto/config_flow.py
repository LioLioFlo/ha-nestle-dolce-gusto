"""Config flow for the Dolce Gusto NEO."""

import logging
from typing import Any

import probatio
from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import callback

from .client import NeoError, NeoPairingError, async_read
from .const import CONF_SENSITIVE, CONF_SERIAL, DOMAIN
from .protocol import SERVICE_UUID

_LOGGER = logging.getLogger(__name__)


def _title(address: str) -> str:
    return f"Dolce Gusto NEO ({address[-5:]})"


class NeoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a machine and pair with it."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._address = ""

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return NeoOptionsFlow()

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle a machine found by Home Assistant."""
        return await self._async_selected(discovery_info.address)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick a machine."""
        if user_input is not None:
            return await self._async_selected(user_input[CONF_ADDRESS])
        configured = self._async_current_ids(include_ignore=False)
        machines = {
            info.address: _title(info.address)
            for info in bluetooth.async_discovered_service_info(self.hass)
            if SERVICE_UUID in info.service_uuids and info.address not in configured
        }
        if not machines:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user",
            data_schema=probatio.Schema(
                {probatio.Required(CONF_ADDRESS): probatio.In(machines)}
            ),
        )

    async def _async_selected(self, address: str) -> ConfigFlowResult:
        await self.async_set_unique_id(address, raise_on_progress=False)
        self._abort_if_unique_id_configured()
        self._address = address
        self.context["title_placeholders"] = {"name": _title(address)}
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pair with the machine, once the user has woken it."""
        errors: dict[str, str] = {}
        if user_input is not None:
            device = bluetooth.async_ble_device_from_address(
                self.hass, self._address, connectable=True
            )
            if device is None:
                errors["base"] = "cannot_connect"
            else:
                try:
                    data = await async_read(device, pair=True)
                except NeoPairingError as err:
                    _LOGGER.warning("Pairing failed: %s", err)
                    errors["base"] = "pairing_failed"
                except NeoError as err:
                    _LOGGER.warning("Connection failed: %s", err)
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(
                        title=_title(self._address),
                        data={CONF_ADDRESS: self._address, CONF_SERIAL: data.serial},
                    )
        self._set_confirm_only()
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"name": _title(self._address)},
            errors=errors,
        )


class NeoOptionsFlow(OptionsFlow):
    """Allow or block the sensitive actions."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the only option."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        allowed = self.config_entry.options.get(CONF_SENSITIVE, False)
        return self.async_show_form(
            step_id="init",
            data_schema=probatio.Schema(
                {probatio.Required(CONF_SENSITIVE, default=allowed): bool}
            ),
        )
