"""Config flow and entity tests."""

import time
from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bleak.backends.scanner import AdvertisementData
from homeassistant.components.bluetooth import (
    BluetoothChange,
    BluetoothServiceInfoBleak,
)
from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.nestle_dolce_gusto.client import (
    NeoError,
    NeoPairingError,
    NeoRejectedError,
    NeoStateError,
)
from custom_components.nestle_dolce_gusto.const import DOMAIN
from custom_components.nestle_dolce_gusto.protocol import SERVICE_UUID, Action, NeoData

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
    time=time.monotonic() + 3600,
    tx_power=None,
)
DATA = NeoData(
    serial="TEST",
    state="brewing",
    error="no_error",
    alerts=frozenset({"no_water"}),
    counters={"pod_drinks": 7},
    capsule_code=9999,
    firmware="1.2.3",
)
FLOW = "custom_components.nestle_dolce_gusto.config_flow"
COORDINATOR = "custom_components.nestle_dolce_gusto.coordinator"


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
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.sw_version == "1.2.3"
    assert hass.states.get("binary_sensor.dolce_gusto_neo_water_missing").state == "on"
    capsule = hass.states.get("sensor.dolce_gusto_neo_capsule_experimental")
    assert capsule.state == "Unknown capsule (code 9999)"

    # Home Assistant does not report identical advertisements: the timer must
    # keep reading while the machine is heard, and notice when it goes to sleep.
    last_heard = f"{COORDINATOR}.bluetooth.async_last_service_info"
    later = AsyncMock(return_value=NeoData(state="ready", counters={"pod_drinks": 8}))
    coordinator._last_attempt = None
    with (
        patch(f"{COORDINATOR}.bluetooth.async_ble_device_from_address"),
        patch(f"{COORDINATOR}.async_read", later),
        patch(f"{COORDINATOR}.async_send", AsyncMock(side_effect=NeoError)),
        patch(last_heard, return_value=MagicMock(time=time.monotonic())),
    ):
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=16))
        await hass.async_block_till_done(wait_background_tasks=True)
    later.assert_awaited_once()
    assert hass.states.get(state).state == "ready"
    assert hass.states.get(drinks).state == "8"

    with patch(last_heard, return_value=MagicMock(time=time.monotonic() - 61)):
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=32))
        await hass.async_block_till_done()
    assert hass.states.get(state).state == "asleep"
    assert hass.states.get(drinks).state == "8"

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_every_control_is_disabled_by_default(hass) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    controls = [
        item
        for item in er.async_entries_for_config_entry(
            er.async_get(hass), entry.entry_id
        )
        if item.domain in ("button", "number", "switch")
    ]
    assert len(controls) == 15
    assert all(item.disabled for item in controls)


async def test_send_reports_problems_and_keeps_identified_capsule(hass) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    coordinator = entry.runtime_data
    with pytest.raises(HomeAssistantError):
        await coordinator.async_send(Action.STOP)
    with (
        patch(f"{COORDINATOR}.bluetooth.async_ble_device_from_address"),
        patch(f"{COORDINATOR}.async_read", AsyncMock(return_value=DATA)),
        patch(
            f"{COORDINATOR}.async_send",
            AsyncMock(
                side_effect=[
                    NeoStateError,
                    NeoRejectedError,
                    NeoError,
                    b"006D0001",
                ]
            ),
        ),
    ):
        for key in ("wrong_state", "rejected", "command_failed"):
            with pytest.raises(HomeAssistantError) as err:
                await coordinator.async_send(Action.START_BREWING)
            assert err.value.translation_key == key
        await coordinator.async_send(Action.IDENTIFY_CAPSULE)
    await hass.async_block_till_done()
    state = hass.states.get("sensor.dolce_gusto_neo_capsule_experimental")
    assert state.attributes["pod_code"] == 109
    assert state.attributes["pouch_code"] == 1
    assert "Espresso" in state.state


async def test_identified_capsule_is_forgotten_once_removed(hass) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    coordinator = entry.runtime_data
    coordinator.identified = (109, None)
    with (
        patch(f"{COORDINATOR}.bluetooth.async_ble_device_from_address"),
        patch(
            f"{COORDINATOR}.async_read",
            AsyncMock(return_value=NeoData(state="no_capsule")),
        ),
    ):
        await coordinator.async_refresh()
    assert coordinator.identified is None


async def test_capsule_is_identified_once_after_each_reading(hass) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    coordinator = entry.runtime_data
    read = AsyncMock()
    send = AsyncMock(side_effect=[b"006D0001", NeoError, b"006EFFFF"])
    with (
        patch(f"{COORDINATOR}.bluetooth.async_ble_device_from_address"),
        patch(f"{COORDINATOR}.async_read", read),
        patch(f"{COORDINATOR}.async_send", send),
    ):
        for state, calls, identified in (
            ("no_capsule", 0, None),
            ("reading_capsule", 0, None),
            ("ready", 1, (109, 1)),
            ("ready", 1, (109, 1)),
            ("brewing", 1, (109, 1)),
            ("reading_capsule", 1, None),
            ("ready", 2, None),  # a failure does not break the reading
            ("ready", 2, None),
            ("reading_capsule", 2, None),
            ("ready", 3, (110, None)),
        ):
            read.return_value = NeoData(state=state)
            await coordinator.async_refresh()
            assert coordinator.last_update_success
            assert send.await_count == calls
            assert coordinator.identified == identified
    assert all(call.args[1] is Action.IDENTIFY_CAPSULE for call in send.await_args_list)


async def test_idle_machine_is_left_alone_to_fall_asleep(hass) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    coordinator = entry.runtime_data
    read = AsyncMock(return_value=NeoData(state="waiting_for_capsule"))

    async def poll(last_reading: float) -> int:
        """Number of readings after one tick, the last being that old."""
        read.reset_mock()
        coordinator._last_attempt = time.monotonic() - last_reading
        heard = MagicMock(time=time.monotonic())
        with (
            patch(f"{COORDINATOR}.bluetooth.async_ble_device_from_address"),
            patch(f"{COORDINATOR}.async_read", read),
            patch(
                f"{COORDINATOR}.bluetooth.async_last_service_info", return_value=heard
            ),
        ):
            coordinator._async_poll(dt_util.utcnow())
            await hass.async_block_till_done(wait_background_tasks=True)
        return read.await_count

    assert await poll(15) == 1  # just woken up
    assert await poll(15) == 1  # still within the active period
    coordinator._active_until = 0.0
    assert await poll(15) == 0
    assert await poll(330) == 0  # longer than the 5 minute sleep timer
    assert await poll(346) == 1  # still awake and unchanged: wait twice as long
    assert await poll(346) == 0
    read.return_value = NeoData(state="brewing")
    assert await poll(691) == 1  # something changed: follow it closely
    assert await poll(15) == 1
    assert coordinator._idle_interval == 345


async def test_live_measurements_do_not_look_like_activity() -> None:
    assert NeoData(monitoring={"flow": 1}) == NeoData(monitoring={"flow": 2})


async def test_read_recipe(hass) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    send = AsyncMock(return_value=b"3/0/460\0")
    with patch.object(entry.runtime_data, "async_send", send):
        result = await hass.services.async_call(
            DOMAIN,
            "read_recipe",
            {"config_entry_id": entry.entry_id, "side": "pouch", "index": 2},
            blocking=True,
            return_response=True,
        )
    send.assert_awaited_once_with(Action.READ_POUCH_RECIPE, b"\x02")
    assert result["text"] == "3/0/460"


async def test_sensitive_actions_are_blocked_until_allowed(hass) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    machine = {"config_entry_id": entry.entry_id}
    calls = (
        ("reset_recipe", {"side": "pod", "capsule_code": 110}, False),
        ("read_log", {"log": "events", "next": True}, True),
        ("connect_wifi", {"ssid": "Home", "password": "test"}, False),
    )
    send = AsyncMock(return_value=b"OK")
    command = AsyncMock(return_value=b"\x01")
    with (
        patch.object(entry.runtime_data, "async_send", send),
        patch.object(entry.runtime_data, "async_command", command),
    ):
        for name, data, response in calls:
            with pytest.raises(ServiceValidationError):
                await hass.services.async_call(
                    DOMAIN, name, machine | data, True, return_response=response
                )
        send.assert_not_called()
        command.assert_not_called()

        flow = await hass.config_entries.options.async_init(entry.entry_id)
        await hass.config_entries.options.async_configure(
            flow["flow_id"], {"allow_sensitive_actions": True}
        )
        for name, data, response in calls:
            await hass.services.async_call(
                DOMAIN, name, machine | data, True, return_response=response
            )
    send.assert_awaited_once_with(Action.RESET_POD_RECIPE, b"\x00\x6e")
    assert command.await_count == 2


async def test_replayed_advertisement_does_not_wake_the_machine(hass) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    coordinator = entry.runtime_data
    coordinator._async_seen(
        MagicMock(time=time.monotonic() - 300), BluetoothChange.ADVERTISEMENT
    )
    assert not coordinator.awake
