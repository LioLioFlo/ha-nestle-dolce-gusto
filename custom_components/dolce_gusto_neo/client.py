"""Bluetooth client for the Dolce Gusto NEO.

The only write in this file enables pairing during the initial setup. Nothing
here can start a drink, a rinse or any other action on the machine.
"""

import asyncio

from bleak import BleakClient
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import establish_connection

from . import protocol as p
from .protocol import NeoData


class NeoError(Exception):
    """The machine could not be read."""


class NeoPairingError(NeoError):
    """The Bluetooth link could not be encrypted."""


async def async_read(device: BLEDevice, *, pair: bool = False) -> NeoData:
    """Connect, read everything and disconnect.

    With ``pair`` the machine is asked to accept a new pairing if the link
    cannot be encrypted with an existing one.
    """
    try:
        client = await _connect(device)
        try:
            try:
                await client.pair()
            except BleakError as err:
                if not pair:
                    raise NeoPairingError(str(err)) from err
                if not client.is_connected:
                    client = await _connect(device)
                await _new_pairing(client)
            return await _read_all(client)
        finally:
            await client.disconnect()
    except NotImplementedError as err:
        raise NeoPairingError("The Bluetooth adapter does not support pairing") from err
    except (BleakError, TimeoutError) as err:
        raise NeoError(str(err) or type(err).__name__) from err


async def _connect(device: BLEDevice) -> BleakClient:
    return await establish_connection(BleakClient, device, device.address)


async def _new_pairing(client: BleakClient) -> None:
    """Put the machine in pairing mode, then pair."""
    await client.write_gatt_char(
        p.CHAR_PAIRING_STATUS, bytes([p.PAIRING_ENABLED]), response=True
    )
    for _ in range(10):
        status = await client.read_gatt_char(p.CHAR_PAIRING_STATUS)
        if status and status[0] == p.PAIRING_ENABLED:
            break
        await asyncio.sleep(0.2)
    else:
        raise NeoPairingError("The machine did not enter pairing mode")
    try:
        await client.pair()
    except BleakError as err:
        raise NeoPairingError(str(err)) from err


async def _read_all(client: BleakClient) -> NeoData:
    async def read(uuid: str) -> bytes:
        return bytes(await client.read_gatt_char(uuid))

    return NeoData(
        serial=p.parse_serial(await read(p.CHAR_SERIAL)),
        state=p.parse_state(await read(p.CHAR_STATE)),
        error=p.parse_error(await read(p.CHAR_ERROR)),
        alerts=p.parse_alerts(await read(p.CHAR_ALERT)),
        progress=p.parse_progress(await read(p.CHAR_PROGRESS)),
        active_standby=p.parse_active_standby(await read(p.CHAR_HMI)),
        counters=p.parse_counters(await read(p.CHAR_COUNTERS)),
        capsule_code=p.parse_capsule_code(await read(p.CHAR_EXTRACTION_LOG)),
    )
