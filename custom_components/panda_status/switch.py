# Copyright (c) 2025-2026 Mitchell / ping-localhost

"""Switch platform for Panda Status integration."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from custom_components.panda_status import tools
from homeassistant.components.switch import (
    SwitchDeviceClass,
    SwitchEntity,
    SwitchEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import callback

from .entity import PandaStatusEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .coordinator import PandaStatusDataUpdateCoordinator
    from .data import PandaStatusConfigEntry

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    entry: PandaStatusConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the panda_status switch platform."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            PandaStatusAPSwitch(
                coordinator=coordinator,
                entity_description=SwitchEntityDescription(
                    key="ap",
                    name="AP Enabled",
                    icon="mdi:toggle-switch",
                    entity_category=EntityCategory.CONFIG,
                    device_class=SwitchDeviceClass.SWITCH,
                ),
            ),
            PandaStatusRGBIdleSwitch(
                coordinator=coordinator,
                entity_description=SwitchEntityDescription(
                    key="rgb_idle_light",
                    name="RGB Idle Light (Switch)",
                    icon="mdi:toggle-switch",
                    entity_category=EntityCategory.CONFIG,
                    device_class=SwitchDeviceClass.SWITCH,
                    entity_registry_enabled_default=False,
                ),
            ),
        ]
    )


class PandaStatusAPSwitch(PandaStatusEntity, SwitchEntity):
    """Representation of the AP Switch."""

    def __init__(
        self,
        coordinator: PandaStatusDataUpdateCoordinator,
        entity_description: SwitchEntityDescription,
    ) -> None:
        """
        Initialize the AP Switch entity.

        Args:
            coordinator: The data update coordinator for panda_status.
            entity_description: Description of the switch entity.

        """
        super().__init__(coordinator, entity_description)
        self.entity_description = entity_description
        self._attr_is_on = self._get_state_from_data()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._attr_is_on = self._get_state_from_data()
        self.async_write_ha_state()

    def _get_state_from_data(self) -> bool | None:
        """Get the current state from coordinator data."""
        last_msg = tools.extract_value(self.coordinator.data, "ap.on")
        if last_msg is not None:
            return last_msg == 1
        return None

    async def async_turn_on(self, **kwargs: Any) -> None:  # noqa: ARG002
        """Turn on the AP."""
        await self.coordinator.config_entry.runtime_data.client.async_send(
            '{"ap":{"on":1}}'
        )
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:  # noqa: ARG002
        """Turn off the AP."""
        await self.coordinator.config_entry.runtime_data.client.async_send(
            '{"ap":{"on":0}}'
        )
        await self.coordinator.async_request_refresh()


class PandaStatusRGBIdleSwitch(PandaStatusEntity, SwitchEntity):
    """RGB idle-light power switch retained for existing installations."""

    def __init__(
        self,
        coordinator: PandaStatusDataUpdateCoordinator,
        entity_description: SwitchEntityDescription,
    ) -> None:
        """Initialize the legacy idle-light switch."""
        super().__init__(coordinator, entity_description)
        self.entity_description = entity_description
        self._attr_is_on = self._get_state_from_data()

    def _get_state_from_data(self) -> bool | None:
        """Get the current state from coordinator data."""
        brightness = tools.get_idle_light_brightness(self.coordinator.data)
        return brightness > 0 if brightness is not None else None

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        if self.coordinator.idle_light_refresh_pending:
            self.async_write_ha_state()
            return
        self._attr_is_on = self._get_state_from_data()
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:  # noqa: ARG002
        """Turn on the RGB Idle Light."""
        self._attr_is_on = True
        self.async_write_ha_state()

        client = self.coordinator.config_entry.runtime_data.client
        try:
            await client.async_send_many(
                (
                    tools.create_idle_light_mode_payload(),
                    tools.create_idle_light_payload(brightness=100),
                )
            )
        finally:
            self.coordinator.schedule_idle_light_reconnect()

    async def async_turn_off(self, **kwargs: Any) -> None:  # noqa: ARG002
        """Turn off the RGB Idle Light."""
        self._attr_is_on = False
        self.async_write_ha_state()
        try:
            await self.coordinator.config_entry.runtime_data.client.async_send(
                tools.create_idle_light_payload(brightness=0)
            )
        finally:
            self.coordinator.schedule_idle_light_reconnect()
