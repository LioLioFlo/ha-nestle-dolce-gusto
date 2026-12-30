"""Buttons for the Dolce Gusto NEO.

Every button is disabled by default: some pour hot water or a drink.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import NeoConfigEntry, NeoCoordinator
from .entity import NeoEntity
from .protocol import (
    CHAR_CLOCK,
    CHAR_UPDATE_COMMAND,
    FACTORY_RESET_CODE,
    UPDATE_CHECK,
    UPDATE_START,
    Action,
)

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class NeoButtonDescription(ButtonEntityDescription):
    """Button description with what it sends."""

    press_fn: Callable[[NeoCoordinator], Awaitable[object]]


def _button(
    key: str,
    category: EntityCategory | None,
    press_fn: Callable[[NeoCoordinator], Awaitable[object]],
) -> NeoButtonDescription:
    return NeoButtonDescription(
        key=key,
        translation_key=key,
        entity_category=category,
        entity_registry_enabled_default=False,
        press_fn=press_fn,
    )


async def _set_clock(coordinator: NeoCoordinator) -> None:
    """Set the clock, which counts seconds in local time."""
    local = dt_util.now().replace(tzinfo=UTC)
    await coordinator.async_write(
        CHAR_CLOCK, int(local.timestamp()).to_bytes(4, "little")
    )


BUTTONS = (
    *(
        _button(
            action.name.lower(),
            category,
            lambda coordinator, action=action: coordinator.async_send(action),
        )
        for action, category in (
            (Action.READ_CAPSULE, None),
            (Action.IDENTIFY_CAPSULE, None),
            (Action.START_BREWING, None),
            (Action.STOP, None),
            (Action.START_RINSING, EntityCategory.CONFIG),
            (Action.START_DESCALING, EntityCategory.CONFIG),
            (Action.NEEDLE_SERVICE, EntityCategory.CONFIG),
        )
    ),
    _button("set_clock", EntityCategory.CONFIG, _set_clock),
    _button(
        "check_update",
        EntityCategory.DIAGNOSTIC,
        lambda coordinator: coordinator.async_write(CHAR_UPDATE_COMMAND, UPDATE_CHECK),
    ),
    _button(
        "start_update",
        EntityCategory.CONFIG,
        lambda coordinator: coordinator.async_write(CHAR_UPDATE_COMMAND, UPDATE_START),
    ),
    _button(
        "factory_reset",
        EntityCategory.CONFIG,
        lambda coordinator: coordinator.async_send(
            Action.FACTORY_RESET, FACTORY_RESET_CODE
        ),
    ),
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
        await self.entity_description.press_fn(self.coordinator)
