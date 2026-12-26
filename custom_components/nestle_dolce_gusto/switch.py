"""Switch for the Dolce Gusto NEO, disabled by default like every control."""

from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import NeoConfigEntry
from .entity import NeoEntity
from .protocol import Action

PARALLEL_UPDATES = 1

ACTIVE_STANDBY = SwitchEntityDescription(
    key="active_standby",
    translation_key="active_standby",
    entity_category=EntityCategory.CONFIG,
    entity_registry_enabled_default=False,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NeoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switch."""
    async_add_entities([NeoStandbySwitch(entry.runtime_data, ACTIVE_STANDBY)])


class NeoStandbySwitch(NeoEntity, SwitchEntity):
    """Active standby setting."""

    @property
    def is_on(self) -> bool | None:
        """Return the last known setting."""
        data = self.coordinator.data
        return data.active_standby if data else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable active standby."""
        await self.coordinator.async_send(Action.SET_ACTIVE_STANDBY, b"\x01")

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable active standby."""
        await self.coordinator.async_send(Action.SET_ACTIVE_STANDBY, b"\x00")
