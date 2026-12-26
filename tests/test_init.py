"""Config flow and entity tests."""

import time
from unittest.mock import AsyncMock, MagicMock, patch

from bleak.backends.scanner import AdvertisementData
from homeassistant.components.bluetooth import (
    BluetoothChange,
    BluetoothServiceInfoBleak,
)
from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dolce_gusto_neo.client import NeoError, NeoPairingError
from custom_components.dolce_gusto_neo.const import DOMAIN
from custom_components.dolce_gusto_neo.protocol import SERVICE_UUID, NeoData

ADDRESS = "AA:BB:CC:DD:EE:FF"
INFO = BluetoothServiceInfoBleak(
    name="n2_TEST",
    address=ADDRESS,
    rssi=-60,
    manufacturer_data={},
    service_data={},
    service_uuids=[SERVICE_UUID],
    source="local",
    device=MagicMock(address=ADDRESS),
    advertisement=AdvertisementData("n2_TEST", {}, {}, [SERVICE_UUID], None, -60, ()),
    connectable=True,
    time=time.monotonic(),
    tx_power=None,
)
DATA = NeoData(
    serial="TEST",
    state="brewing",
    error="no_error",
    alerts=frozenset({"no_water"}),
    counters={"pod_drinks": 7},
    capsule_code=9999,
)
FLOW = "custom_components.dolce_gusto_neo.config_flow"
COORDINATOR = "custom_components.dolce_gusto_neo.coordinator"


async def test_flow_recovers_from_errors(hass) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=INFO
    )
    assert result["step_id"] == "confirm"
    flow = result["flow_id"]
    result = await hass.config_entries.flow.async_configure(flow, {})
    assert result["errors"] == {"base": "cannot_connect"}
    with (
        patch(f"{FLOW}.bluetooth.async_ble_device_from_address"),
        patch(f"{FLOW}.async_read", side_effect=[NeoPairingError, NeoError, DATA]),
    ):
        result = await hass.config_entries.flow.async_configure(flow, {})
        assert result["errors"] == {"base": "pairing_failed"}
        result = await hass.config_entries.flow.async_configure(flow, {})
        assert result["errors"] == {"base": "cannot_connect"}
        result = await hass.config_entries.flow.async_configure(flow, {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == ADDRESS
    assert result["data"] == {"address": ADDRESS, "serial": "TEST"}
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=INFO
    )
    assert result["reason"] == "already_configured"


async def test_user_flow(hass) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["reason"] == "no_devices_found"
    with patch(f"{FLOW}.bluetooth.async_discovered_service_info", return_value=[INFO]):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": ADDRESS}
    )
    assert result["step_id"] == "confirm"


async def test_sleep_wake_and_keep_values(hass) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS, "serial": "TEST"}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    state = "sensor.dolce_gusto_neo_state"
    drinks = "sensor.dolce_gusto_neo_pod_drinks"
    assert hass.states.get(state).state == "asleep"
    assert hass.states.get(drinks).state == "unavailable"

    coordinator = entry.runtime_data
    read = AsyncMock(return_value=DATA)
    with (
        patch(f"{COORDINATOR}.bluetooth.async_ble_device_from_address"),
        patch(f"{COORDINATOR}.async_read", read),
    ):
        for _ in range(3):
            coordinator._async_seen(INFO, BluetoothChange.ADVERTISEMENT)
        await hass.async_block_till_done(wait_background_tasks=True)
    read.assert_awaited_once()
    assert hass.states.get(state).state == "brewing"
    assert hass.states.get(drinks).state == "7"
    assert hass.states.get("binary_sensor.dolce_gusto_neo_running").state == "on"
    assert hass.states.get("binary_sensor.dolce_gusto_neo_water_missing").state == "on"
    capsule = hass.states.get("sensor.dolce_gusto_neo_capsule_experimental")
    assert capsule.state == "Unknown capsule (code 9999)"

    coordinator._async_gone(INFO)
    assert hass.states.get(state).state == "asleep"
    assert hass.states.get(drinks).state == "7"
    assert hass.states.get("binary_sensor.dolce_gusto_neo_running").state == "off"

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
