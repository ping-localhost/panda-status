# Copyright (c) 2025-2026 Mitchell / ping-localhost

"""Light platform for Panda Status integration."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any, ClassVar

from custom_components.panda_status import tools
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ColorMode,
    LightEntity,
    LightEntityDescription,
)
from homeassistant.core import callback

from .entity import PandaStatusEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .coordinator import PandaStatusDataUpdateCoordinator
    from .data import PandaStatusConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    entry: PandaStatusConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Panda Status light platform."""
    async_add_entities(
        [
            PandaStatusIdleLight(
                coordinator=entry.runtime_data.coordinator,
                entity_description=LightEntityDescription(
                    key="rgb_idle_light",
                    name="RGB Idle Light",
                    icon="mdi:lightbulb",
                ),
            )
        ]
    )


class PandaStatusIdleLight(PandaStatusEntity, LightEntity):
    """Control the RGB idle light's power and brightness."""

    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes: ClassVar[set[ColorMode]] = {ColorMode.BRIGHTNESS}

    def __init__(
        self,
        coordinator: PandaStatusDataUpdateCoordinator,
        entity_description: LightEntityDescription,
    ) -> None:
        """Initialize the idle light entity."""
        super().__init__(coordinator, entity_description)
        self.entity_description = entity_description
        self._update_from_coordinator()

    def _update_from_coordinator(self) -> None:
        """Update cached state using the device's reported brightness."""
        device_brightness = tools.get_idle_light_brightness(self.coordinator.data)
        self._attr_is_on = tools.get_idle_light_on(self.coordinator.data)
        self._attr_brightness = tools.to_ha_brightness(device_brightness)

    def _current_mode(self) -> int:
        """Return the active light-effect mode."""
        mode = tools.extract_value(self.coordinator.data, "settings.current_mode")
        return mode if isinstance(mode, int) and not isinstance(mode, bool) else 0

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self._update_from_coordinator()
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on the light, optionally setting brightness."""
        brightness = kwargs.get(ATTR_BRIGHTNESS)
        if brightness == 0:
            await self.async_turn_off()
            return

        if brightness is None:
            device_brightness = None
        else:
            device_brightness = tools.to_device_brightness(brightness)

        await self.coordinator.config_entry.runtime_data.client.async_send(
            tools.create_idle_light_payload(
                is_on=True,
                current_mode=self._current_mode(),
                brightness=device_brightness,
            )
        )
        self._attr_is_on = True
        if device_brightness is not None:
            self._attr_brightness = tools.to_ha_brightness(device_brightness)
        self.async_write_ha_state()
        self.hass.async_create_task(self._async_reconcile_after_delay())

    async def async_turn_off(self, **kwargs: Any) -> None:  # noqa: ARG002
        """Turn off the light."""
        await self.coordinator.config_entry.runtime_data.client.async_send(
            tools.create_idle_light_payload(
                is_on=False,
                current_mode=self._current_mode(),
            )
        )
        self._attr_is_on = False
        self.async_write_ha_state()
        self.hass.async_create_task(self._async_reconcile_after_delay())

    async def _async_reconcile_after_delay(self) -> None:
        """Refresh after the device has had time to apply a command."""
        await asyncio.sleep(1)
        await self.coordinator.async_request_refresh()
