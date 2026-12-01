# Copyright (c) 2025-2026 Mitchell / ping-localhost

"""Adds config flow for PandaStatus."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_NAME, CONF_URL
from homeassistant.core import callback
from homeassistant.helpers import selector

from . import const, tools
from .const import DOMAIN, LOGGER
from .websocket import PandaStatusWebsocketCommunicationError, PandaStatusWebsocketError


class PandaStatusFlowHandler(ConfigFlow, domain=DOMAIN):
    """Config flow for PandaStatus."""

    VERSION = 1
    MINOR_VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        _config_entry: Any,
    ) -> PandaStatusOptionsFlow:
        """Create the options flow."""
        return PandaStatusOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle a flow initialized by the user."""
        errors = {}
        if user_input is not None:
            try:
                url = tools.validate_url(user_input.get(CONF_URL))
            except vol.Invalid:
                errors[CONF_URL] = const.INVALID_URL_FORMAT
            else:
                try:
                    initial_data = await tools.test_credentials(url=url)
                except PandaStatusWebsocketCommunicationError as exception:
                    LOGGER.error(exception)
                    errors["base"] = "connection"
                except PandaStatusWebsocketError as exception:
                    LOGGER.exception(exception)
                    errors["base"] = "unknown"
                else:
                    await self.async_set_unique_id(url)
                    self._abort_if_unique_id_configured()

                    device_name = user_input.get(CONF_NAME) or tools.get_device_name(
                        initial_data=initial_data
                    )

                    return self.async_create_entry(
                        title=device_name,
                        data={
                            CONF_URL: url,
                            CONF_NAME: device_name,
                        },
                    )

        # Ensure default value for URL is provided
        suggested_values = {
            CONF_URL: "ws://192.168.0.33/ws",
        }
        if user_input:
            suggested_values.update(user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                data_schema=_config_schema(),
                suggested_values=suggested_values,
            ),
            errors=errors,
            last_step=True,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Update an existing Panda Status entry."""
        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        if entry is None:
            return self.async_abort(reason="unknown")

        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                url = tools.validate_url(user_input.get(CONF_URL))
            except vol.Invalid:
                errors[CONF_URL] = const.INVALID_URL_FORMAT
            else:
                try:
                    initial_data = await tools.test_credentials(url=url)
                except PandaStatusWebsocketCommunicationError:
                    errors["base"] = "connection"
                except PandaStatusWebsocketError:
                    errors["base"] = "unknown"
                else:
                    name = user_input.get(CONF_NAME) or tools.get_device_name(
                        initial_data=initial_data
                    )
                    return self.async_update_reload_and_abort(
                        entry,
                        unique_id=url,
                        title=name,
                        data={CONF_URL: url, CONF_NAME: name},
                        options={CONF_URL: url, CONF_NAME: name},
                    )

        suggested_values = {
            CONF_URL: entry.data.get(CONF_URL),
            CONF_NAME: entry.data.get(CONF_NAME),
        }
        if user_input:
            suggested_values.update(user_input)

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                _config_schema(),
                suggested_values,
            ),
            errors=errors,
        )


def _config_schema() -> vol.Schema:
    """Return the Panda Status configuration schema."""
    return vol.Schema(
        {
            vol.Required(CONF_URL): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.URL)
            ),
            vol.Optional(CONF_NAME): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
            ),
        }
    )


class PandaStatusOptionsFlow(OptionsFlowWithReload):
    """Manage Panda Status entry settings."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Update Panda Status settings."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                url = tools.validate_url(user_input.get(CONF_URL))
            except vol.Invalid:
                errors[CONF_URL] = const.INVALID_URL_FORMAT
            else:
                try:
                    initial_data = await tools.test_credentials(url=url)
                except PandaStatusWebsocketCommunicationError:
                    errors["base"] = "connection"
                except PandaStatusWebsocketError:
                    errors["base"] = "unknown"
                else:
                    name = user_input.get(CONF_NAME) or tools.get_device_name(
                        initial_data=initial_data
                    )
                    return self.async_create_entry(
                        title="",
                        data={
                            CONF_URL: url,
                            CONF_NAME: name,
                        },
                    )

        suggested_values = {
            CONF_URL: self.config_entry.data.get(CONF_URL),
            CONF_NAME: self.config_entry.data.get(CONF_NAME),
            **self.config_entry.options,
        }
        if user_input:
            suggested_values.update(user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                _config_schema(),
                suggested_values,
            ),
            errors=errors,
        )
