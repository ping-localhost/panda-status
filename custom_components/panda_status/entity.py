# Copyright (c) 2025-2026 Mitchell / ping-localhost

"""PandaStatusEntity class."""

from __future__ import annotations

from typing import TYPE_CHECKING

from custom_components.panda_status import tools
from homeassistant.const import CONF_NAME
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PandaStatusDataUpdateCoordinator

if TYPE_CHECKING:
    from homeassistant.helpers.entity import EntityDescription


class PandaStatusEntity(CoordinatorEntity[PandaStatusDataUpdateCoordinator]):
    """PandaStatusEntity class."""

    def __init__(
        self,
        coordinator: PandaStatusDataUpdateCoordinator,
        entity_description: EntityDescription,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        settings = {**entry.data, **entry.options}

        self._attr_device_info = DeviceInfo(
            manufacturer="BigTreeTech",
            model="Panda Status",
            sw_version=tools.extract_value(coordinator.data, "settings.fw_version"),
            name=settings[CONF_NAME],
            identifiers={
                (
                    entry.domain,
                    entry.entry_id,
                )
            },
        )

        entry_identifier = (
            coordinator.config_entry.unique_id or coordinator.config_entry.entry_id
        )
        self._attr_unique_id = f"{DOMAIN}_{entry_identifier}_{entity_description.key}"
