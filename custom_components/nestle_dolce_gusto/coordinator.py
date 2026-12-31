"""Coordinator for the Dolce Gusto NEO.

The machine only advertises while it is awake. Home Assistant reports the first
advertisement, then stays silent as long as the content does not change, so a
timer checks when the machine was last heard.

Every connection restarts the machine's sleep timer, measured at 5 minutes on a
NEO Latte. Readings are therefore frequent only after it wakes up or while
something changes, then they stop just long enough for it to fall asleep.
"""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta

from bleak.backends.device import BLEDevice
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
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import (
    NeoError,
    NeoRejectedError,
    NeoStateError,
    async_read,
    async_send,
    async_write,
)
from .const import CONF_SERIAL, DOMAIN
from .protocol import BUSY_STATES, Action, NeoData, parse_identified_capsules

_LOGGER = logging.getLogger(__name__)

POLL_INTERVAL = timedelta(seconds=15)
MIN_INTERVAL = 10.0
ASLEEP_AFTER = 60.0
# Only connect to a machine heard this recently: it may have just fallen asleep.
HEARD_RECENTLY = 20.0
ACTIVE_FOR = 60.0
# The 5 minute sleep timer, the reading itself and HEARD_RECENTLY, with a margin.
IDLE_INTERVAL = 345.0
MAX_IDLE_INTERVAL = 3600.0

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
        self._identify = True
        self._last_attempt: float | None = None
        self._active_until = 0.0
        self._idle_interval = IDLE_INTERVAL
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
                if data.state in ("no_capsule", "reading_capsule"):
                    self.identified = None
                    self._identify = True
                elif data.state == "ready" and self._identify:
                    await self._async_identify(device)
        except NeoError as err:
            raise UpdateFailed(f"Could not read the machine: {err}") from err
        self._async_show_versions(data)
        if data != self.data or data.state in BUSY_STATES:
            self._active_until = time.monotonic() + ACTIVE_FOR
            self._idle_interval = IDLE_INTERVAL
        elif self._last_attempt >= self._active_until:
            # Still awake after the pause: another machine may need longer.
            self._idle_interval = min(self._idle_interval * 2, MAX_IDLE_INTERVAL)
        return data

    @callback
    def _async_show_versions(self, data: NeoData) -> None:
        """Show the firmware version on the device page."""
        registry = dr.async_get(self.hass)
        if data.firmware is None:
            return
        for device in dr.async_entries_for_config_entry(
            registry, self.config_entry.entry_id
        ):
            registry.async_update_device(device.id, sw_version=data.firmware)

    async def _async_identify(self, device: BLEDevice) -> None:
        """Ask once which capsule was just read. This only returns its code."""
        self._identify = False
        try:
            response = await async_send(device, Action.IDENTIFY_CAPSULE)
        except NeoError as err:
            _LOGGER.debug("Could not identify the capsule: %s", err)
        else:
            self.identified = parse_identified_capsules(response)

    async def async_command[T](self, command: Callable[[BLEDevice], Awaitable[T]]) -> T:
        """Run something the user asked for."""
        device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if device is None:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="asleep"
            )
        try:
            async with self._lock:
                result = await command(device)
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
        return result

    async def async_send(self, action: Action, parameters: bytes = b"") -> bytes:
        """Send an action chosen by the user and return the response."""
        response = await self.async_command(
            lambda device: async_send(device, action, parameters)
        )
        if action is Action.IDENTIFY_CAPSULE:
            self.identified = parse_identified_capsules(response)
            self._identify = False
        await self.async_refresh()
        return response

    async def async_write(self, uuid: str, data: bytes) -> None:
        """Write one value chosen by the user."""
        await self.async_command(lambda device: async_write(device, uuid, data))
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
            async_track_time_interval(self.hass, self._async_poll, POLL_INTERVAL)
        )

    @callback
    def _async_poll(self, now: datetime) -> None:
        """Read the machine while it is heard, else consider it asleep."""
        if self._lock.locked():
            return
        info = bluetooth.async_last_service_info(
            self.hass, self.address, connectable=True
        )
        age = time.monotonic() - info.time if info else ASLEEP_AFTER
        if age < HEARD_RECENTLY:
            self._async_heard()
        elif age >= ASLEEP_AFTER and self.awake:
            self.awake = False
            self.identified = None
            self._identify = True
            self.async_update_listeners()

    @callback
    def _async_seen(
        self, info: BluetoothServiceInfoBleak, change: BluetoothChange
    ) -> None:
        # Home Assistant replays old advertisements after a restart.
        if time.monotonic() - info.time < HEARD_RECENTLY:
            self._async_heard()

    @callback
    def _async_heard(self) -> None:
        now = time.monotonic()
        if not self.awake:
            self.awake = True
            self._active_until = now + ACTIVE_FOR
            self._idle_interval = IDLE_INTERVAL
            self.async_update_listeners()
        interval = MIN_INTERVAL if now < self._active_until else self._idle_interval
        if self._last_attempt is None or now - self._last_attempt >= interval:
            self._last_attempt = now
            self.config_entry.async_create_background_task(
                self.hass, self.async_refresh(), name=f"{DOMAIN} refresh"
            )
