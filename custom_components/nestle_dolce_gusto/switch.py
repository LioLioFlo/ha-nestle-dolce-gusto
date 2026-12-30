"""Switches for the Dolce Gusto NEO, disabled by default like every control."""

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
MONITORING = SwitchEntityDescription(
    key="monitoring",
    translation_key="monitoring",
    entity_category=EntityCategory.DIAGNOSTIC,
    entity_registry_enabled_default=False,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NeoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches."""
    async_add_entities(
        [
            NeoStandbySwitch(entry.runtime_data, ACTIVE_STANDBY),
            NeoMonitoringSwitch(entry.runtime_data, MONITORING),
        ]
    )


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


class NeoMonitoringSwitch(NeoEntity, SwitchEntity):
    """Monitoring mode. The machine does not report whether it is on."""

    _attr_assumed_state = True
    _attr_is_on: bool | None = None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Ask the machine for live measurements."""
        await self.coordinator.async_send(Action.SET_MONITORING, b"\x01")
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop the live measurements."""
        await self.coordinator.async_send(Action.SET_MONITORING, b"\x00")
        self._attr_is_on = False
        self.async_write_ha_state()
