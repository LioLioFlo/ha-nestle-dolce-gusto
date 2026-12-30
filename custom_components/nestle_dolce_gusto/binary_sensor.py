"""Binary sensors for the Dolce Gusto NEO."""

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
from .protocol import ALERTS

PARALLEL_UPDATES = 0


BINARY_SENSORS = tuple(
    BinarySensorEntityDescription(
        key=name,
        translation_key=name,
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=(
            None
            if name in ("descaling_needed", "no_water")
            else EntityCategory.DIAGNOSTIC
        ),
    )
    for name in ALERTS
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NeoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    async_add_entities(
        NeoAlertSensor(entry.runtime_data, item) for item in BINARY_SENSORS
    )


class NeoAlertSensor(NeoEntity, BinarySensorEntity):
    """One of the machine's own alerts."""

    @property
    def is_on(self) -> bool | None:
        """Return whether the alert was active at the last reading."""
        data = self.coordinator.data
        if data is None or data.alerts is None:
            return None
        return self.entity_description.key in data.alerts
