"""Bluetooth client tests."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bleak.exc import BleakError

from custom_components.nestle_dolce_gusto import protocol as p
from custom_components.nestle_dolce_gusto.client import (
    NeoPairingError,
    NeoRejectedError,
    NeoStateError,
    async_read,
    async_send,
)


def _client(pair_results):
    client = MagicMock(is_connected=True)
    client.pair = AsyncMock(side_effect=pair_results)
    client.disconnect = AsyncMock()
    client.write_gatt_char = AsyncMock()

    async def read(uuid):
        return b"\x02" if uuid == p.CHAR_PAIRING_STATUS else bytes(120)

    client.read_gatt_char = AsyncMock(side_effect=read)
    return client


def _patch(client):
    return patch(
        "custom_components.nestle_dolce_gusto.client.establish_connection",
        AsyncMock(return_value=client),
    )


async def test_known_machine_is_never_written_to() -> None:
    client = _client([None])
    with _patch(client):
        assert (await async_read(MagicMock())).state == "init"
    client.write_gatt_char.assert_not_called()
    client.disconnect.assert_awaited_once()


async def test_lost_pairing_is_not_renewed_silently() -> None:
    client = _client([BleakError("refused")])
    with _patch(client), pytest.raises(NeoPairingError):
        await async_read(MagicMock())
    client.write_gatt_char.assert_not_called()
    client.disconnect.assert_awaited_once()


async def test_first_pairing_only_writes_pairing_mode() -> None:
    client = _client([BleakError("refused"), None])
    with _patch(client):
        await async_read(MagicMock(), pair=True)
    client.write_gatt_char.assert_awaited_once_with(
        p.CHAR_PAIRING_STATUS, b"\x02", response=True
    )


def _control_client(state: int, response: bytes):
    client = _client([None])
    client.read_gatt_char = AsyncMock(return_value=state.to_bytes(2, "little"))
    client.start_notify = AsyncMock()

    async def write(*args, **kwargs):
        client.start_notify.await_args.args[1](None, bytearray(response))

    client.write_gatt_char = AsyncMock(side_effect=write)
    return client


async def test_action_frame() -> None:
    client = _control_client(5, b"OK;")
    with _patch(client):
        await async_send(MagicMock(), p.Action.SET_ACTIVE_STANDBY, b"\x01")
    client.write_gatt_char.assert_awaited_once_with(
        p.CHAR_ACTION_REQUEST, b"\x08\x01", response=True
    )


async def test_pouring_actions_are_blocked_in_the_wrong_state() -> None:
    for action, state in (
        (p.Action.START_BREWING, 5),
        (p.Action.START_RINSING, 17),
        (p.Action.START_DESCALING, 17),
    ):
        client = _control_client(state, b"OK")
        with _patch(client), pytest.raises(NeoStateError):
            await async_send(MagicMock(), action)
        client.write_gatt_char.assert_not_called()


async def test_refused_action() -> None:
    client = _control_client(17, b"PAR")
    with _patch(client), pytest.raises(NeoRejectedError):
        await async_send(MagicMock(), p.Action.START_BREWING)
    client.write_gatt_char.assert_awaited_once()


def test_identified_capsules() -> None:
    assert p.parse_identified_capsules(b"006D0001") == (109, 1)
    assert p.parse_identified_capsules(b"006D0000") == (109, None)
    assert p.parse_identified_capsules(b"006EFFFF") == (110, None)
    assert p.parse_identified_capsules(b"KO") == (None, None)


def _capsule_client(states: list[int]):
    client = _control_client(9, b"OK")
    client.read_gatt_char = AsyncMock(
        side_effect=[state.to_bytes(2, "little") for state in states]
    )
    return client


async def test_start_drink_reads_the_capsule_first() -> None:
    client = _capsule_client([9, 9, 4, 4, 17])
    with _patch(client), patch("asyncio.sleep", AsyncMock()):
        await async_send(MagicMock(), p.Action.START_BREWING)
    assert [call.args[1] for call in client.write_gatt_char.await_args_list] == [
        b"\x0d",
        b"\x01",
    ]


async def test_no_drink_when_the_capsule_is_not_accepted() -> None:
    for states in ([9, 4, 14], [9, *[4] * 30]):
        client = _capsule_client(states)
        with (
            _patch(client),
            patch("asyncio.sleep", AsyncMock()),
            pytest.raises(NeoStateError),
        ):
            await async_send(MagicMock(), p.Action.START_BREWING)
        client.write_gatt_char.assert_awaited_once()
