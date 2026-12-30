"""The Dolce Gusto NEO integration."""

import voluptuous as vol
from homeassistant.const import Platform
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_get_config_entry
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN
from .coordinator import NeoConfigEntry, NeoCoordinator
from .protocol import Action

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SENSOR,
    Platform.SWITCH,
]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
READ_RECIPE_SCHEMA = vol.Schema(
    {
        vol.Required("config_entry_id"): cv.string,
        vol.Required("side"): vol.In(("pod", "pouch")),
        vol.Required("index"): vol.All(vol.Coerce(int), vol.Range(min=0, max=255)),
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the action that reads a recipe stored in the machine."""

    async def read_recipe(call: ServiceCall) -> ServiceResponse:
        entry: NeoConfigEntry = async_get_config_entry(
            hass, DOMAIN, call.data["config_entry_id"]
        )
        action = (
            Action.READ_POD_RECIPE
            if call.data["side"] == "pod"
            else Action.READ_POUCH_RECIPE
        )
        response = await entry.runtime_data.async_send(
            action, bytes([call.data["index"]])
        )
        return {
            "text": response.decode("ascii", "replace").rstrip("\0"),
            "hex": response.hex(),
        }

    hass.services.async_register(
        DOMAIN,
        "read_recipe",
        read_recipe,
        schema=READ_RECIPE_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    return True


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
