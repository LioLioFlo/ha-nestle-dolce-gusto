"""Descaling thresholds of the Dolce Gusto NEO, disabled by default.

The machine accepts a new threshold but cannot tell the current one.
"""

from homeassistant.components.number import (
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import NeoConfigEntry
from .entity import NeoEntity
from .protocol import Action

PARALLEL_UPDATES = 1

ACTIONS = {
    "descaling_threshold": Action.SET_DESCALING_THRESHOLD,
    "pouch_descaling_threshold": Action.SET_POUCH_DESCALING_THRESHOLD,
}
NUMBERS = tuple(
    NumberEntityDescription(
        key=key,
        translation_key=key,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        native_min_value=1,
        native_max_value=32767,
        native_step=1,
        mode=NumberMode.BOX,
    )
    for key in ACTIONS
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NeoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the thresholds."""
    async_add_entities(NeoThreshold(entry.runtime_data, item) for item in NUMBERS)


class NeoThreshold(NeoEntity, NumberEntity):
    """A threshold, unknown until it is set from here."""

    _attr_assumed_state = True

    async def async_set_native_value(self, value: float) -> None:
        """Send the new threshold."""
        await self.coordinator.async_send(
            ACTIONS[self.entity_description.key], int(value).to_bytes(2, "big")
        )
        self._attr_native_value = value
        self.async_write_ha_state()
