"""Binary sensors for the Dolce Gusto NEO."""

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import NeoConfigEntry
from .entity import NeoEntity
from .protocol import BUSY_STATES, NO_ERROR, NeoData

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class NeoBinaryDescription(BinarySensorEntityDescription):
    """Binary sensor description with its value getter."""

    value_fn: Callable[[NeoData], bool | None]


def _alert(name: str) -> Callable[[NeoData], bool | None]:
    return lambda data: None if data.alerts is None else name in data.alerts


BINARY_SENSORS = (
    NeoBinaryDescription(
        key="problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda data: None if data.error is None else data.error != NO_ERROR,
    ),
    NeoBinaryDescription(
        key="descaling_needed",
        translation_key="descaling_needed",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=_alert("descaling_needed"),
    ),
    NeoBinaryDescription(
        key="no_water",
        translation_key="no_water",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=_alert("no_water"),
    ),
    NeoBinaryDescription(
        key="active_standby",
        translation_key="active_standby",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.active_standby,
    ),
)
BUSY = NeoBinaryDescription(
    key="busy",
    device_class=BinarySensorDeviceClass.RUNNING,
    value_fn=lambda data: data.state in BUSY_STATES,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NeoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            NeoBusySensor(coordinator, BUSY),
            *(NeoBinarySensor(coordinator, item) for item in BINARY_SENSORS),
        ]
    )


class NeoBinarySensor(NeoEntity, BinarySensorEntity):
    """An on/off value read from the machine."""

    entity_description: NeoBinaryDescription

    @property
    def is_on(self) -> bool | None:
        """Return the last known value."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)


class NeoBusySensor(NeoBinarySensor):
    """Whether the machine is working."""

    @property
    def available(self) -> bool:
        """The activity is not kept when a reading fails."""
        return not self.coordinator.awake or self.coordinator.last_update_success

    @property
    def is_on(self) -> bool | None:
        """A sleeping machine is never busy."""
        return super().is_on if self.coordinator.awake else False
