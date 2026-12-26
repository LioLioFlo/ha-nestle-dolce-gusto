"""Buttons for the Dolce Gusto NEO.

Every button is disabled by default: some pour hot water or a drink.
"""

from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import NeoConfigEntry
from .entity import NeoEntity
from .protocol import Action

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class NeoButtonDescription(ButtonEntityDescription):
    """Button description with its action."""

    action: Action


BUTTONS = tuple(
    NeoButtonDescription(
        key=action.name.lower(),
        translation_key=action.name.lower(),
        entity_category=category,
        entity_registry_enabled_default=False,
        action=action,
    )
    for action, category in (
        (Action.START_BREWING, None),
        (Action.STOP, None),
        (Action.START_RINSING, EntityCategory.CONFIG),
        (Action.START_DESCALING, EntityCategory.CONFIG),
        (Action.NEEDLE_SERVICE, EntityCategory.CONFIG),
        (Action.READ_CAPSULE, EntityCategory.DIAGNOSTIC),
        (Action.IDENTIFY_CAPSULE, EntityCategory.DIAGNOSTIC),
    )
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NeoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons."""
    async_add_entities(NeoButton(entry.runtime_data, item) for item in BUTTONS)


class NeoButton(NeoEntity, ButtonEntity):
    """Ask the machine for one action."""

    entity_description: NeoButtonDescription

    @property
    def available(self) -> bool:
        """Actions need the machine to be awake."""
        return self.coordinator.awake

    async def async_press(self) -> None:
        """Send the action."""
        await self.coordinator.async_send(self.entity_description.action)
