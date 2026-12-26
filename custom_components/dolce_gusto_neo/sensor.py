"""Sensors for the Dolce Gusto NEO."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .capsules import CAPSULES
from .coordinator import NeoConfigEntry
from .entity import NeoEntity
from .protocol import COUNTERS, ERRORS, OTHER_ERROR, STATES, NeoData

PARALLEL_UPDATES = 0

ASLEEP = "asleep"


@dataclass(frozen=True, kw_only=True)
class NeoSensorDescription(SensorEntityDescription):
    """Sensor description with its value getter."""

    value_fn: Callable[[NeoData], int | str | None]


def _capsule_name(data: NeoData) -> str | None:
    if (code := data.capsule_code) is None:
        return None
    return CAPSULES.get(code, f"Unknown capsule (code {code})")


STATE = NeoSensorDescription(
    key="state",
    translation_key="state",
    device_class=SensorDeviceClass.ENUM,
    options=[ASLEEP, *STATES.values()],
    value_fn=lambda data: data.state,
)
CAPSULE = NeoSensorDescription(
    key="capsule", translation_key="capsule", value_fn=_capsule_name
)
SENSORS = (
    NeoSensorDescription(
        key="progress",
        translation_key="progress",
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
            *(NeoSensor(coordinator, description) for description in SENSORS),
        ]
    )


class NeoSensor(NeoEntity, SensorEntity):
    """A value read from the machine."""

    entity_description: NeoSensorDescription

    @property
    def native_value(self) -> int | str | None:
        """Return the last known value."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)


class NeoStateSensor(NeoSensor):
    """State of the machine, including when it cannot be reached."""

    @property
    def available(self) -> bool:
        """The state is not kept when a reading fails."""
        return not self.coordinator.awake or self.coordinator.last_update_success

    @property
    def native_value(self) -> int | str | None:
        """Return the state, or asleep when the machine is not advertising."""
        return super().native_value if self.coordinator.awake else ASLEEP


class NeoCapsuleSensor(NeoSensor):
    """Capsule found in the machine's extraction log."""

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose the raw code so unknown capsules can be reported."""
        if self.coordinator.data is None:
            return None
        return {"code": self.coordinator.data.capsule_code}
