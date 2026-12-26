"""Coordinator for the Dolce Gusto NEO.

The machine only advertises while it is awake. Each advertisement may trigger
a reading, at most once per MIN_INTERVAL so the official app can still connect.
"""

import asyncio
import logging
import time

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import (
    BluetoothCallbackMatcher,
    BluetoothChange,
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import (
    NeoError,
    NeoRejectedError,
    NeoStateError,
    async_read,
    async_send,
)
from .const import CONF_SERIAL, DOMAIN
from .protocol import Action, NeoData, parse_identified_capsules

_LOGGER = logging.getLogger(__name__)

MIN_INTERVAL = 60.0

type NeoConfigEntry = ConfigEntry[NeoCoordinator]


class NeoCoordinator(DataUpdateCoordinator[NeoData | None]):
    """Read the machine when it is awake and keep the last known values."""

    config_entry: NeoConfigEntry

    def __init__(self, hass: HomeAssistant, entry: NeoConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN)
        self.address: str = entry.data[CONF_ADDRESS]
        self.serial: str | None = entry.data.get(CONF_SERIAL)
        self.awake = False
        self.identified: tuple[int | None, int | None] | None = None
        self._last_attempt: float | None = None
        self._lock = asyncio.Lock()

    async def _async_update_data(self) -> NeoData:
        self._last_attempt = time.monotonic()
        device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if device is None:
            raise UpdateFailed("The machine is asleep or out of Bluetooth range")
        try:
            async with self._lock:
                data = await async_read(device)
        except NeoError as err:
            raise UpdateFailed(f"Could not read the machine: {err}") from err
        if data.state == "no_capsule":
            self.identified = None
        return data

    async def async_send(self, action: Action, parameters: bytes = b"") -> None:
        """Send an action chosen by the user, then read the machine again."""
        device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if device is None:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="asleep"
            )
        try:
            async with self._lock:
                response = await async_send(device, action, parameters)
        except NeoStateError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="wrong_state"
            ) from err
        except NeoRejectedError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="rejected"
            ) from err
        except NeoError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        if action is Action.IDENTIFY_CAPSULE:
            self.identified = parse_identified_capsules(response)
        await self.async_refresh()

    @callback
    def async_start(self) -> None:
        """Follow the machine's Bluetooth presence."""
        entry = self.config_entry
        entry.async_on_unload(
            bluetooth.async_register_callback(
                self.hass,
                self._async_seen,
                BluetoothCallbackMatcher(address=self.address, connectable=True),
                BluetoothScanningMode.PASSIVE,
            )
        )
        entry.async_on_unload(
            bluetooth.async_track_unavailable(
                self.hass, self._async_gone, self.address, connectable=True
            )
        )

    @callback
    def _async_seen(
        self, info: BluetoothServiceInfoBleak, change: BluetoothChange
    ) -> None:
        if not self.awake:
            self.awake = True
            self.async_update_listeners()
        now = time.monotonic()
        if self._last_attempt is None or now - self._last_attempt >= MIN_INTERVAL:
            self._last_attempt = now
            self.config_entry.async_create_background_task(
                self.hass, self.async_refresh(), name=f"{DOMAIN} refresh"
            )

    @callback
    def _async_gone(self, info: BluetoothServiceInfoBleak) -> None:
        self.awake = False
        self.identified = None
        self.async_update_listeners()
