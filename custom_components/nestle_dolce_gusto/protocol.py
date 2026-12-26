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
CHAR_PAIRING_STATUS: Final = _uuid("0103")
CHAR_STATE: Final = _uuid("0201")
CHAR_ERROR: Final = _uuid("0202")
CHAR_ALERT: Final = _uuid("0203")
CHAR_PROGRESS: Final = _uuid("0204")
CHAR_ACTION_REQUEST: Final = _uuid("0301")
CHAR_ACTION_RESPONSE: Final = _uuid("0302")
CHAR_HMI: Final = _uuid("0303")
CHAR_COUNTERS: Final = _uuid("0305")
CHAR_EXTRACTION_LOG: Final = _uuid("0306")

PAIRING_ENABLED: Final = 2
NO_CAPSULE_CODES: Final = (0, 0xFFFF)


class Action(IntEnum):
    """Actions this integration can ask for. See docs/COMMANDS.md."""

    START_BREWING = 1
    START_RINSING = 2
    START_DESCALING = 3
    STOP = 4
    SET_ACTIVE_STANDBY = 8
    IDENTIFY_CAPSULE = 12
    READ_CAPSULE = 13
    NEEDLE_SERVICE = 19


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
WAITING_FOR_CAPSULE: Final = "waiting_for_capsule"
READING_CAPSULE: Final = "reading_capsule"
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


@dataclass(slots=True)
class NeoData:
    """One complete reading of the machine."""

    serial: str | None = None
    state: str | None = None
    error: str | None = None
    alerts: frozenset[str] | None = None
    progress: int | None = None
    active_standby: bool | None = None
    counters: dict[str, int] = field(default_factory=dict)
    capsule_code: int | None = None


def _u16(data: bytes, offset: int = 0) -> int | None:
    if len(data) < offset + 2:
        return None
    return int.from_bytes(data[offset : offset + 2], "little")


def parse_serial(data: bytes) -> str | None:
    """Decode the serial number."""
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


def parse_progress(data: bytes) -> int | None:
    """Decode the brewing progress."""
    return _u16(data)


def parse_active_standby(data: bytes) -> bool | None:
    """Decode the active standby setting (last byte of the HMI status)."""
    return data[3] == 1 if len(data) >= 4 else None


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
