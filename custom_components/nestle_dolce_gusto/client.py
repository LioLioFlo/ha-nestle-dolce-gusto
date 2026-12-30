"""Bluetooth client for the Dolce Gusto NEO.

Reading never writes to the machine. Two functions do: _new_pairing, during the
initial setup, and async_send, when the user operates a control or to ask which
capsule was just read.
"""

import asyncio

from bleak import BleakClient
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import establish_connection

from . import protocol as p
from .protocol import REQUIRED_STATE, Action, NeoData

RESPONSE_TIMEOUT = 10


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

    An action is never sent twice, even when the response is lost.
    """
    try:
        client = await _connect(device)
        try:
            await client.pair()
            if required := REQUIRED_STATE.get(action):
                state = p.parse_state(bytes(await client.read_gatt_char(p.CHAR_STATE)))
                if state != required:
                    raise NeoStateError(f"The machine is not in the {required} state")
            response: asyncio.Future[bytes] = asyncio.get_running_loop().create_future()

            def _received(_: object, data: bytearray) -> None:
                if not response.done():
                    response.set_result(bytes(data))

            await client.start_notify(p.CHAR_ACTION_RESPONSE, _received)
            await client.write_gatt_char(
                p.CHAR_ACTION_REQUEST, bytes([action]) + parameters, response=True
            )
            async with asyncio.timeout(RESPONSE_TIMEOUT):
                result = await response
        finally:
            await client.disconnect()
    except NotImplementedError as err:
        raise NeoPairingError("The Bluetooth adapter does not support pairing") from err
    except (BleakError, TimeoutError) as err:
        raise NeoError(str(err) or type(err).__name__) from err
    if result.startswith(b"PAR") or (
        action not in p.DATA_ACTIONS and not p.is_accepted(result)
    ):
        raise NeoRejectedError(result[:16].hex())
    return result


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

    async def read_optional(uuid: str) -> bytes:
        """Read a value that a firmware may not offer."""
        try:
            return await read(uuid)
        except BleakError:
            if not client.is_connected:
                raise
            return b""

    hmi = await read(p.CHAR_HMI)
    led_color, led_mode, connectivity_led = p.parse_leds(hmi)
    wifi_state, wifi_ssid, wifi_ip = p.parse_wifi(await read_optional(p.CHAR_WIFI))
    return NeoData(
        serial=p.parse_text(await read(p.CHAR_SERIAL)),
        state=p.parse_state(await read(p.CHAR_STATE)),
        error=p.parse_error(await read(p.CHAR_ERROR)),
        alerts=p.parse_alerts(await read(p.CHAR_ALERT)),
        progress=p.parse_progress(await read(p.CHAR_PROGRESS)),
        active_standby=p.parse_active_standby(hmi),
        counters=p.parse_counters(await read(p.CHAR_COUNTERS)),
        capsule_code=p.parse_capsule_code(await read(p.CHAR_EXTRACTION_LOG)),
        led_color=led_color,
        led_mode=led_mode,
        connectivity_led=connectivity_led,
        wifi_state=wifi_state,
        wifi_ssid=wifi_ssid,
        wifi_ip=wifi_ip,
        wifi_mac=p.parse_mac(await read_optional(p.CHAR_WIFI_MAC)),
        update=p.parse_update(await read_optional(p.CHAR_UPDATE)),
        firmware=p.parse_text(await read_optional(p.CHAR_FIRMWARE)),
        software=p.parse_text(await read_optional(p.CHAR_SOFTWARE)),
        monitoring=p.parse_monitoring(await read_optional(p.CHAR_MONITORING)),
    )
