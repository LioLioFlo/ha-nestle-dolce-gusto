"""Actions for the Dolce Gusto NEO that need parameters.

Those that change or remove something stay blocked until the user allows
sensitive actions in the options of the integration.
"""

import probatio as vol
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_get_config_entry

from .client import async_connect_wifi, async_read_log
from .const import CONF_SENSITIVE, DOMAIN
from .coordinator import NeoConfigEntry, NeoCoordinator
from .protocol import CHAR_EVENT_LOG, CHAR_EXTRACTION_LOG, Action

ENTRY = {vol.Required("config_entry_id"): cv.string}
SIDE = {vol.Required("side"): vol.In(("pod", "pouch"))}
LOGS = {"extractions": CHAR_EXTRACTION_LOG, "events": CHAR_EVENT_LOG}


def _coordinator(call: ServiceCall, *, sensitive: bool) -> NeoCoordinator:
    entry: NeoConfigEntry = async_get_config_entry(
        call.hass, DOMAIN, call.data["config_entry_id"]
    )
    if sensitive and not entry.options.get(CONF_SENSITIVE):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="sensitive_blocked"
        )
    return entry.runtime_data


async def _read_recipe(call: ServiceCall) -> ServiceResponse:
    action = (
        Action.READ_POD_RECIPE
        if call.data["side"] == "pod"
        else Action.READ_POUCH_RECIPE
    )
    response = await _coordinator(call, sensitive=False).async_send(
        action, bytes([call.data["index"]])
    )
    return {
        "text": response.decode("ascii", "replace").rstrip("\0"),
        "hex": response.hex(),
    }


async def _reset_recipe(call: ServiceCall) -> None:
    action = (
        Action.RESET_POD_RECIPE
        if call.data["side"] == "pod"
        else Action.RESET_POUCH_RECIPE
    )
    await _coordinator(call, sensitive=True).async_send(
        action, call.data["capsule_code"].to_bytes(2, "big")
    )


async def _read_log(call: ServiceCall) -> ServiceResponse:
    advance: bool = call.data["next"]
    entry = await _coordinator(call, sensitive=advance).async_command(
        lambda device: async_read_log(device, LOGS[call.data["log"]], advance=advance)
    )
    return {"hex": entry.hex()}


async def _connect_wifi(call: ServiceCall) -> None:
    await _coordinator(call, sensitive=True).async_command(
        lambda device: async_connect_wifi(
            device, call.data["ssid"], call.data["password"]
        )
    )


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register every action."""
    hass.services.async_register(
        DOMAIN,
        "read_recipe",
        _read_recipe,
        schema=vol.Schema(
            {
                **ENTRY,
                **SIDE,
                vol.Required("index"): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=255)
                ),
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        "reset_recipe",
        _reset_recipe,
        schema=vol.Schema(
            {
                **ENTRY,
                **SIDE,
                vol.Required("capsule_code"): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=32767)
                ),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "read_log",
        _read_log,
        schema=vol.Schema(
            {
                **ENTRY,
                vol.Required("log"): vol.In(tuple(LOGS)),
                vol.Optional("next", default=False): cv.boolean,
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        "connect_wifi",
        _connect_wifi,
        schema=vol.Schema(
            {
                **ENTRY,
                vol.Required("ssid"): vol.All(cv.string, vol.Length(min=1, max=32)),
                vol.Required("password"): vol.All(cv.string, vol.Length(max=63)),
            }
        ),
    )
