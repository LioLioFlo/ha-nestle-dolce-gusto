"""Bluetooth client tests."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bleak.exc import BleakError

from custom_components.dolce_gusto_neo import protocol as p
from custom_components.dolce_gusto_neo.client import NeoPairingError, async_read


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
        "custom_components.dolce_gusto_neo.client.establish_connection",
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
