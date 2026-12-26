"""The Dolce Gusto NEO integration."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import NeoConfigEntry, NeoCoordinator

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SENSOR,
    Platform.SWITCH,
]


async def async_setup_entry(hass: HomeAssistant, entry: NeoConfigEntry) -> bool:
    """Set up a machine.

    The machine is asleep most of the time, so setup does not wait for it.
    """
    coordinator = NeoCoordinator(hass, entry)
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.async_start()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: NeoConfigEntry) -> bool:
    """Unload a machine."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
