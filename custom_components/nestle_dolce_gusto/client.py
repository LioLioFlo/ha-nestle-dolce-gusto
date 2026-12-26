"""Bluetooth client for the Dolce Gusto NEO.

Reading never writes to the machine. Two functions do: _new_pairing, during the
initial setup, and async_send, only when the user operates a control.
"""

import asyncio

from bleak import BleakClient
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import establish_connection

from . import protocol as p
from .protocol import REQUIRED_STATE, Action, NeoData

RESPONSE_TIMEOUT = 10
READING_CHECKS = 30


class NeoError(Exception):
    """The machine could not be read."""


class NeoPairingError(NeoError):
    """The Bluetooth link could not be encrypted."""


class NeoStateError(NeoError):
    """The machine is not in the state needed for this action."""


class NeoRejectedError(NeoError):
    """The machine refused the action."""


async def async_send(
    device: BLEDevice, action: Action, parameters: bytes = b""
) -> bytes:
    """Send one action and return the machine's response.

    An action is never sent twice, even when the response is lost. Starting a
    drink first reads the capsule when the machine has not done it yet.
    """
    try:
        client = await _connect(device)
        try:
            await client.pair()
            responses: asyncio.Queue[bytes] = asyncio.Queue()
            await client.start_notify(
                p.CHAR_ACTION_RESPONSE,
                lambda _, data: responses.put_nowait(bytes(data)),
            )
            if required := REQUIRED_STATE.get(action):
                state = await _read_state(client)
                if action is Action.START_BREWING and state == p.WAITING_FOR_CAPSULE:
                    await _request(client, responses, Action.READ_CAPSULE)
                    state = await _wait_until_ready(client)
                if state != required:
                    raise NeoStateError(f"The machine is not in the {required} state")
            return await _request(client, responses, action, parameters)
        finally:
            await client.disconnect()
    except NotImplementedError as err:
        raise NeoPairingError("The Bluetooth adapter does not support pairing") from err
    except (BleakError, TimeoutError) as err:
        raise NeoError(str(err) or type(err).__name__) from err


async def _request(
    client: BleakClient,
    responses: asyncio.Queue[bytes],
    action: Action,
    parameters: bytes = b"",
) -> bytes:
    """Write one action, once, and check the machine's response."""
    while not responses.empty():  # a late response to the previous action
        responses.get_nowait()
    await client.write_gatt_char(
        p.CHAR_ACTION_REQUEST, bytes([action]) + parameters, response=True
    )
    async with asyncio.timeout(RESPONSE_TIMEOUT):
        result = await responses.get()
    if result.startswith(b"PAR") or (
        action is not Action.IDENTIFY_CAPSULE and not p.is_accepted(result)
    ):
        raise NeoRejectedError(result[:16].hex())
    return result


async def _read_state(client: BleakClient) -> str | None:
    return p.parse_state(bytes(await client.read_gatt_char(p.CHAR_STATE)))


async def _wait_until_ready(client: BleakClient) -> str | None:
    """Follow the capsule reading, which takes about 13 seconds."""
    state: str | None = None
    for _ in range(READING_CHECKS):
        await asyncio.sleep(1)
        state = await _read_state(client)
        if state not in (p.WAITING_FOR_CAPSULE, p.READING_CAPSULE):
            break
    return state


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
