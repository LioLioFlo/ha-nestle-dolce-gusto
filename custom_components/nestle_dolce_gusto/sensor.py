"""Sensors for the Dolce Gusto NEO."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .capsules import CAPSULES
from .coordinator import NeoConfigEntry
from .entity import NeoEntity
from .protocol import (
    COUNTERS,
    ERRORS,
    LED_COLORS,
    LED_MODES,
    MONITORING_VALUES,
    OTHER_ERROR,
    READER_STATES,
    STATES,
    UPDATE_STATES,
    VALVE_POSITIONS,
    WIFI_STATES,
    NeoData,
)

PARALLEL_UPDATES = 0

ASLEEP = "asleep"


@dataclass(frozen=True, kw_only=True)
class NeoSensorDescription(SensorEntityDescription):
    """Sensor description with its value getter."""

    value_fn: Callable[[NeoData], float | str | datetime | None]


def _capsule_name(code: int | None) -> str | None:
    if code is None:
        return None
    return CAPSULES.get(code, f"Unknown capsule (code {code})")


def _local_time(seconds: int | None) -> datetime | None:
    if seconds is None:
        return None
    return datetime.fromtimestamp(seconds, UTC).replace(
        tzinfo=dt_util.get_default_time_zone()
    )


STATE = NeoSensorDescription(
    key="state",
    translation_key="state",
    device_class=SensorDeviceClass.ENUM,
    options=[ASLEEP, *STATES.values()],
    value_fn=lambda data: data.state,
)
CAPSULE = NeoSensorDescription(
    key="capsule", translation_key="capsule", value_fn=lambda data: data.capsule_code
)
SENSORS = (
    NeoSensorDescription(
        key="progress",
        translation_key="progress",
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.progress,
    ),
    NeoSensorDescription(
        key="error",
        translation_key="error",
        device_class=SensorDeviceClass.ENUM,
        options=[*ERRORS.values(), OTHER_ERROR],
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.error,
    ),
    *(
        NeoSensorDescription(
            key=name,
            translation_key=name,
            state_class=SensorStateClass.TOTAL_INCREASING,
            entity_category=EntityCategory.DIAGNOSTIC,
            value_fn=lambda data, name=name: data.counters.get(name),
        )
        for name in COUNTERS
    ),
    *(
        NeoSensorDescription(
            key=name,
            translation_key=name,
            device_class=SensorDeviceClass.ENUM,
            options=list(options),
            entity_category=EntityCategory.DIAGNOSTIC,
            value_fn=lambda data, name=name: getattr(data, name),
        )
        for name, options in (
            ("led_color", LED_COLORS),
            ("led_mode", LED_MODES),
            ("connectivity_led", LED_MODES),
            ("wifi_state", WIFI_STATES.values()),
            ("update", UPDATE_STATES),
        )
    ),
    *(
        NeoSensorDescription(
            key=name,
            translation_key=name,
            entity_category=EntityCategory.DIAGNOSTIC,
            value_fn=lambda data, name=name: getattr(data, name),
        )
        for name in ("wifi_ssid", "wifi_ip", "wifi_mac", "firmware", "software")
    ),
    NeoSensorDescription(
        key="market",
        translation_key="market",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.market,
    ),
    NeoSensorDescription(
        key="clock",
        translation_key="clock",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _local_time(data.clock),
    ),
    # Live measurements: only meaningful while monitoring mode is on.
    *(
        NeoSensorDescription(
            key=name,
            translation_key=name,
            device_class=(
                SensorDeviceClass.TEMPERATURE if name.endswith("temperature") else None
            ),
            native_unit_of_measurement=(
                UnitOfTemperature.CELSIUS if name.endswith("temperature") else None
            ),
            state_class=SensorStateClass.MEASUREMENT,
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
            value_fn=lambda data, name=name: data.monitoring.get(name),
        )
        for name in MONITORING_VALUES
    ),
    *(
        NeoSensorDescription(
            key=name,
            translation_key=name,
            device_class=SensorDeviceClass.ENUM,
            options=list(options),
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
            value_fn=lambda data, name=name: data.monitoring.get(name),
        )
        for name, options in (
            ("valve_position", VALVE_POSITIONS),
            ("pod_reader_state", READER_STATES),
            ("pouch_reader_state", READER_STATES),
        )
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NeoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            NeoStateSensor(coordinator, STATE),
            NeoCapsuleSensor(coordinator, CAPSULE),
            *(
                (NeoWifiSensor if description.key == "wifi_state" else NeoSensor)(
                    coordinator, description
                )
                for description in SENSORS
            ),
        ]
    )


class NeoSensor(NeoEntity, SensorEntity):
    """A value read from the machine."""

    entity_description: NeoSensorDescription

    @property
    def native_value(self) -> float | str | datetime | None:
        """Return the last known value."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)


class NeoWifiSensor(NeoSensor):
    """Wi-Fi state, with the network details as attributes."""

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the access point and the other addresses."""
        data = self.coordinator.data
        return dict(data.wifi_details) if data else None


class NeoStateSensor(NeoSensor):
    """State of the machine, including when it cannot be reached."""

    @property
    def available(self) -> bool:
        """The state is not kept when a reading fails."""
        return not self.coordinator.awake or self.coordinator.last_update_success

    @property
    def native_value(self) -> float | str | datetime | None:
        """Return the state, or asleep when the machine is not advertising."""
        return super().native_value if self.coordinator.awake else ASLEEP


class NeoCapsuleSensor(NeoSensor):
    """Capsule identified on request, else the one in the extraction log."""

    @property
    def _codes(self) -> tuple[int | None, int | None]:
        if self.coordinator.identified is not None:
            return self.coordinator.identified
        data = self.coordinator.data
        return (data.capsule_code if data else None), None

    @property
    def native_value(self) -> str | None:
        """Return the names of the pod and of the pouch, when known."""
        names = [name for code in self._codes if (name := _capsule_name(code))]
        return " + ".join(names) or None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose the raw codes so unknown capsules can be reported."""
        pod, pouch = self._codes
        return {"pod_code": pod, "pouch_code": pouch}
