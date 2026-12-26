"""Base entity for the Dolce Gusto NEO."""

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL, MODEL_ID
from .coordinator import NeoCoordinator


class NeoEntity(CoordinatorEntity[NeoCoordinator]):
    """Entity attached to one machine, keeping its last known value."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: NeoCoordinator, description: EntityDescription
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.address}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            manufacturer=MANUFACTURER,
            model=MODEL,
            model_id=MODEL_ID,
            name="Dolce Gusto NEO",
            serial_number=coordinator.serial,
        )

    @property
    def available(self) -> bool:
        """Values stay valid while the machine sleeps."""
        return self.coordinator.data is not None
