"""Coordinator for the Dolce Gusto NEO.

The machine only advertises while it is awake. Each advertisement may trigger
a reading, at most once per MIN_INTERVAL so the official app can still connect.
"""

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
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import NeoError, async_read
from .const import CONF_SERIAL, DOMAIN
from .protocol import NeoData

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
        self._last_attempt: float | None = None

    async def _async_update_data(self) -> NeoData:
        self._last_attempt = time.monotonic()
        device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if device is None:
            raise UpdateFailed("The machine is asleep or out of Bluetooth range")
        try:
            return await async_read(device)
        except NeoError as err:
            raise UpdateFailed(f"Could not read the machine: {err}") from err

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
        self.async_update_listeners()
