# Copyright (c) 2025-2026 Mitchell / ping-localhost

"""DataUpdateCoordinator for panda_status."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import LOGGER
from .websocket import PandaStatusWebsocketError

_IDLE_LIGHT_REFRESH_DELAY = 3
_MAX_CONSECUTIVE_UPDATE_FAILURES = 3

if TYPE_CHECKING:
    from datetime import timedelta
    import logging

    from homeassistant.core import HomeAssistant

    from .data import PandaStatusConfigEntry


# https://developers.home-assistant.io/docs/integration_fetching_data#coordinated-single-api-poll-for-data-for-all-entities
class PandaStatusDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from the API."""

    config_entry: PandaStatusConfigEntry
    _idle_light_refresh_task: asyncio.Task[None] | None = None
    _idle_light_refresh_pending = False
    _last_update_used_cached_data = False

    def __init__(
        self,
        hass: HomeAssistant,
        logger: logging.Logger,
        name: str,
        config_entry: PandaStatusConfigEntry,
        update_interval: timedelta,
    ) -> None:
        """Initialize the coordinator."""
        self._consecutive_update_failures = 0
        self._last_update_used_cached_data = False
        super().__init__(
            hass,
            logger,
            name=name,
            always_update=False,
            config_entry=config_entry,
            update_interval=update_interval,
        )

    @property
    def idle_light_refresh_pending(self) -> bool:
        """Return whether an idle-light reconnect refresh is pending."""
        return self._idle_light_refresh_pending

    def schedule_idle_light_reconnect(self) -> None:
        """Reconnect once after idle-light commands settle."""
        if self._idle_light_refresh_task is not None:
            self._idle_light_refresh_task.cancel()

        self._idle_light_refresh_pending = True
        self._idle_light_refresh_task = self.hass.async_create_task(
            self._async_refresh_after_idle_light_command()
        )

    async def _async_refresh_after_idle_light_command(self) -> None:
        """Refresh device state after a quiet period."""
        task = asyncio.current_task()
        refreshed = False
        try:
            previous_data = self.data
            await asyncio.sleep(_IDLE_LIGHT_REFRESH_DELAY)
            await self.async_request_refresh()
            refreshed = (
                self.last_update_success
                and not self._last_update_used_cached_data
                and self.data != previous_data
            )
        finally:
            if self._idle_light_refresh_task is task:
                self._idle_light_refresh_task = None
                self._idle_light_refresh_pending = False
                if refreshed:
                    self.async_update_listeners()

    async def _async_update_data(self) -> Any:
        """Update data via library."""
        try:
            data = await self.config_entry.runtime_data.client.async_get_data()
        except PandaStatusWebsocketError as exception:
            self._consecutive_update_failures += 1
            if self.data is None:
                raise ConfigEntryNotReady(exception) from exception
            if self._consecutive_update_failures >= _MAX_CONSECUTIVE_UPDATE_FAILURES:
                raise UpdateFailed(exception) from exception
            self._last_update_used_cached_data = True
            LOGGER.warning(
                "Device update failed (%s/%s); retaining last known state: %s",
                self._consecutive_update_failures,
                _MAX_CONSECUTIVE_UPDATE_FAILURES,
                exception,
            )
            return self.data

        self._consecutive_update_failures = 0
        self._last_update_used_cached_data = False
        return data
