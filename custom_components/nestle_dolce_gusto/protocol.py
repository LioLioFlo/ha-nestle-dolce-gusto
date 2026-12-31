"""Bluetooth protocol of the Dolce Gusto NEO: identifiers and decoders.

Pure functions only, no Home Assistant or Bluetooth import. See
docs/PROTOCOL.md for what has been checked on a real machine.
"""

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Final


def _uuid(short: str) -> str:
    return f"28fa{short}-a1e2-4dd9-8f1e-68b50f63cdef"


SERVICE_UUID: Final = _uuid("0100")
CHAR_SERIAL: Final = _uuid("0101")
CHAR_CLOCK: Final = _uuid("0102")
CHAR_PAIRING_STATUS: Final = _uuid("0103")
CHAR_STATE: Final = _uuid("0201")
CHAR_ERROR: Final = _uuid("0202")
CHAR_ALERT: Final = _uuid("0203")
CHAR_PROGRESS: Final = _uuid("0204")
CHAR_ACTION_REQUEST: Final = _uuid("0301")
CHAR_ACTION_RESPONSE: Final = _uuid("0302")
CHAR_HMI: Final = _uuid("0303")
CHAR_MONITORING: Final = _uuid("0304")
CHAR_COUNTERS: Final = _uuid("0305")
CHAR_EXTRACTION_LOG: Final = _uuid("0306")
CHAR_EVENT_LOG: Final = _uuid("0307")
CHAR_WIFI: Final = "82f21932-f300-4e71-b5f5-714578020395"
CHAR_WIFI_SETUP: Final = "82f21931-f300-4e71-b5f5-714578020395"
CHAR_WIFI_SCAN: Final = "82f21933-f300-4e71-b5f5-714578020395"
CHAR_WIFI_NETWORKS: Final = "82f21934-f300-4e71-b5f5-714578020395"
CHAR_WIFI_MARKET: Final = "82f21936-f300-4e71-b5f5-714578020395"
CHAR_WIFI_MAC: Final = "82f21935-f300-4e71-b5f5-714578020395"
CHAR_UPDATE_COMMAND: Final = "167e3129-a9ff-11e9-a2a3-2a2ae2dbcce4"
CHAR_UPDATE: Final = "167e312a-a9ff-11e9-a2a3-2a2ae2dbcce4"
CHAR_FIRMWARE: Final = "00002a26-0000-1000-8000-00805f9b34fb"
CHAR_SOFTWARE: Final = "00002a28-0000-1000-8000-00805f9b34fb"

PAIRING_ENABLED: Final = 2
UPDATE_CHECK: Final = b"\x00"
UPDATE_START: Final = b"\x01"
LOG_NEXT: Final = b"\x0a"
FACTORY_RESET_CODE: Final = b"\xc7\x04"
NO_CAPSULE_CODES: Final = (0, 0xFFFF)


class Action(IntEnum):
    """Actions this integration can ask for. See docs/COMMANDS.md."""

    START_BREWING = 1
    START_RINSING = 2
    START_DESCALING = 3
    STOP = 4
    SET_DESCALING_THRESHOLD = 5
    RESET_POD_RECIPE = 7
    SET_ACTIVE_STANDBY = 8
    SET_MONITORING = 9
    READ_POD_RECIPE = 10
    IDENTIFY_CAPSULE = 12
    READ_CAPSULE = 13
    RESET_POUCH_RECIPE = 15
    READ_POUCH_RECIPE = 17
    SET_POUCH_DESCALING_THRESHOLD = 18
    NEEDLE_SERVICE = 19
    FACTORY_RESET = 250


# The official app only sends these actions in this state.
REQUIRED_STATE: Final[dict[Action, str]] = {
    Action.START_BREWING: "ready",
    Action.START_RINSING: "no_capsule",
    Action.START_DESCALING: "no_capsule",
}

STATES: Final[dict[int, str]] = {
    0: "init",
    1: "power_on",
    2: "active_standby",
    3: "warning",
    4: "reading_capsule",
    5: "no_capsule",
    6: "hot_water",
    7: "rinsing",
    8: "descaling",
    9: "waiting_for_capsule",
    10: "brewing",
    11: "shutdown",
    12: "error",
    13: "preheating",
    14: "invalid_capsule",
    15: "pouch_service",
    16: "remove_pouch",
    17: "ready",
    18: "cleaning",
}
# These answer with data instead of OK.
DATA_ACTIONS: Final = frozenset(
    {Action.READ_POD_RECIPE, Action.IDENTIFY_CAPSULE, Action.READ_POUCH_RECIPE}
)
BUSY_STATES: Final = frozenset(
    {"hot_water", "rinsing", "descaling", "brewing", "cleaning"}
)

NO_ERROR: Final = "no_error"
ERRORS: Final[dict[int, str]] = {
    0: NO_ERROR,
    1: "pod_unit_position_unknown",
    2: "capsule_blocked",
    5: "pouch_unit_position_unknown",
    7: "pump_overheating",
    10001: "pod_unit_blocked",
    10002: "temperature_sensor",
    10003: "pod_reader",
    10004: "system_failure",
    10005: "heater",
    10006: "pouch_reader",
    10007: "pouch_unit_blocked",
}
OTHER_ERROR: Final = "other"

# Order = bit number.
ALERTS: Final = (
    "descaling_needed",
    "no_water",
    "brewing_aborted",
    "invalid_pod",
    "invalid_pouch",
    "bin_removed",
    "slider_open",
    "door_open",
    "read_required",
    "needle_service",
)

COUNTERS: Final = (
    "pod_drinks",
    "pouch_drinks",
    "pod_and_pouch_drinks",
    "americanos",
    "custom_drinks",
    "rinses",
    "descalings",
    "invalid_capsules",
    "aborted_brews",
    "no_water_events",
    "pod_motor_errors",
    "pouch_motor_errors",
    "heater_errors",
    "hot_water_servings",
)


LED_COLORS: Final = (
    "red",
    "green",
    "blue",
    "white",
    "yellow",
    "pink",
    "orange",
    "turquoise",
    "off",
)
LED_MODES: Final = (
    "off",
    "fixed",
    "blinking_slow",
    "blinking_fast",
    "pulsing",
    "timed_blink_slow",
    "timed_blink_fast",
)
WIFI_STATES: Final[dict[int, str]] = {
    0: "not_configured",
    1: "not_connected",
    2: "connecting",
    3: "connected",
    4: "wps_ongoing",
    16: "connection_failed",
    17: "server_not_reachable",
    24: "mqtt_not_set",
}
UPDATE_STATES: Final = ("up_to_date", "available", "in_progress")
VALVE_POSITIONS: Final = ("hot", "cold", "middle")
READER_STATES: Final = (
    "no_code",
    "code_read",
    "invalid_code",
    "bad_quality",
    "module_error",
    "without_code",
)
# Name and offset of the 2-byte values. Temperatures are in tenths of a degree.
MONITORING_VALUES: Final[dict[str, int]] = {
    "target_temperature": 4,
    "heater_temperature": 6,
    "flow": 8,
    "pump": 10,
    "volume": 12,
    "pod_unit_position": 14,
    "pod_motor_current": 16,
    "pod_max_current_lever": 18,
    "pod_max_current_plate": 20,
    "pouch_unit_position": 23,
    "pouch_motor_current": 25,
}


@dataclass(slots=True)
class NeoData:
    """One complete reading of the machine."""

    serial: str | None = None
    state: str | None = None
    error: str | None = None
    alerts: frozenset[str] | None = None
    progress: float | None = None
    active_standby: bool | None = None
    counters: dict[str, int] = field(default_factory=dict)
    capsule_code: int | None = None
    led_color: str | None = None
    led_mode: str | None = None
    connectivity_led: str | None = None
    wifi_state: str | None = None
    wifi_ssid: str | None = None
    wifi_details: dict[str, str] = field(default_factory=dict)
    wifi_ip: str | None = None
    wifi_mac: str | None = None
    update: str | None = None
    firmware: str | None = None
    software: str | None = None
    market: str | None = None
    # Seconds since 1970, but in local time.
    clock: int | None = field(default=None, compare=False)
    # Left out of comparisons: values that never settle would look like activity
    # and keep the machine awake.
    monitoring: dict[str, float | str | None] = field(
        default_factory=dict, compare=False
    )


def _u16(data: bytes, offset: int = 0) -> int | None:
    if len(data) < offset + 2:
        return None
    return int.from_bytes(data[offset : offset + 2], "little")


def _name(names: tuple[str, ...], data: bytes, offset: int) -> str | None:
    if len(data) <= offset or data[offset] >= len(names):
        return None
    return names[data[offset]]


def parse_text(data: bytes) -> str | None:
    """Decode a zero-terminated text."""
    return data.split(b"\0", 1)[0].decode("ascii", "ignore").strip() or None


def parse_state(data: bytes) -> str | None:
    """Decode the machine state; None when unknown."""
    value = _u16(data)
    return None if value is None else STATES.get(value)


def parse_error(data: bytes) -> str | None:
    """Decode the current error."""
    value = _u16(data)
    return None if value is None else ERRORS.get(value, OTHER_ERROR)


def parse_alerts(data: bytes) -> frozenset[str] | None:
    """Decode the active alerts (bit field)."""
    value = _u16(data)
    if value is None:
        return None
    return frozenset(name for bit, name in enumerate(ALERTS) if value >> bit & 1)


def parse_progress(data: bytes) -> float | None:
    """Decode the brewing progress, sent in tenths of a percent.

    A drink in several steps goes back to 0 at each step. A meaningless 4000 was
    seen once at the start of a drink.
    """
    value = _u16(data)
    return None if value is None or value > 1000 else value / 10


def parse_active_standby(data: bytes) -> bool | None:
    """Decode the active standby setting (last byte of the HMI status)."""
    return data[3] == 1 if len(data) >= 4 else None


def parse_leds(data: bytes) -> tuple[str | None, str | None, str | None]:
    """Decode the button LED colour and mode, and the connectivity LED mode."""
    return (
        _name(LED_COLORS, data, 0),
        _name(LED_MODES, data, 1),
        _name(LED_MODES, data, 2),
    )


def parse_wifi(data: bytes) -> tuple[str | None, str | None, str | None]:
    """Decode the Wi-Fi state, network name and IPv4 address."""
    if len(data) < 28:
        return None, None, None
    address = ".".join(map(str, data[22:26])) if any(data[22:26]) else None
    ssid = data[28:60].split(b"\0", 1)[0].decode("utf-8", "ignore").strip()
    return WIFI_STATES.get(_u16(data, 26)), ssid or None, address


def parse_wifi_details(data: bytes) -> dict[str, str]:
    """Decode the access point and the other network addresses."""
    if len(data) < 28:
        return {}
    addresses = {"dns_1": 6, "dns_2": 10, "gateway": 14, "netmask": 18}
    return {
        "bssid": data[:6].hex(":"),
        **{
            name: ".".join(map(str, data[start : start + 4]))
            for name, start in addresses.items()
        },
    }


def parse_mac(data: bytes) -> str | None:
    """Decode the Wi-Fi MAC address."""
    return data[:6].hex(":") if len(data) >= 6 else None


def parse_clock(data: bytes) -> int | None:
    """Decode the clock: seconds since 1970, in local time."""
    return int.from_bytes(data[:4], "little") or None if len(data) >= 4 else None


def parse_networks(data: bytes) -> dict[str, int]:
    """Decode the Wi-Fi networks the machine sees: name to connection index."""
    networks: dict[str, int] = {}
    for start in range(1, len(data) - 33, 34):
        entry = data[start : start + 34]
        name = entry[2:].split(b"\0", 1)[0].decode("utf-8", "ignore").strip()
        if name:
            networks.setdefault(name, entry[0])
    return networks


def wifi_setup(index: int, password: str) -> bytes:
    """Build the message that joins a scanned network with DHCP."""
    key = password.encode()
    if len(key) > 63:
        raise ValueError("The Wi-Fi password is too long")
    frame = bytearray(119)
    frame[0] = index
    # Security type "unknown": the machine knows it from the scan.
    frame[85] = 255
    frame[21 : 21 + len(key)] = key
    return bytes(frame)


def parse_update(data: bytes) -> str | None:
    """Decode the firmware update status."""
    return _name(UPDATE_STATES, data, 0)


def parse_monitoring(data: bytes) -> dict[str, float | str | None]:
    """Decode the live measurements, only filled in monitoring mode."""
    if len(data) < 29:
        return {}
    values: dict[str, float | str | None] = {
        name: _u16(data, offset) for name, offset in MONITORING_VALUES.items()
    }
    for name in ("target_temperature", "heater_temperature"):
        values[name] = _u16(data, MONITORING_VALUES[name]) / 10
    values["valve_position"] = _name(VALVE_POSITIONS, data, 22)
    values["pod_reader_state"] = _name(READER_STATES, data, 27)
    values["pouch_reader_state"] = _name(READER_STATES, data, 28)
    return values


def parse_counters(data: bytes) -> dict[str, int]:
    """Decode the lifetime counters."""
    return {
        name: value
        for index, name in enumerate(COUNTERS)
        if (value := _u16(data, index * 2)) is not None
    }


def parse_capsule_code(data: bytes) -> int | None:
    """Decode the recipe id of the extraction log entry; None when empty.

    That this id is the capsule code is an assumption, not verified yet.
    """
    return _u16(data, 71) or None


def is_accepted(response: bytes) -> bool:
    """Whether the machine accepted an action."""
    return response.startswith(b"OK")


def parse_identified_capsules(response: bytes) -> tuple[int | None, int | None]:
    """Decode the inserted pod and pouch codes (two 4-digit hexadecimal texts)."""
    try:
        codes = int(response[0:4], 16), int(response[4:8], 16)
    except ValueError:
        return None, None
    pod, pouch = (None if code in NO_CAPSULE_CODES else code for code in codes)
    return pod, pouch
