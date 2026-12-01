# Copyright (c) 2025-2026 Mitchell / ping-localhost

"""Tools for panda_status integration."""

import json
from typing import Any
from urllib.parse import urlparse

import voluptuous as vol

from . import const
from .websocket import PandaStatusWebSocket

DEVICE_BRIGHTNESS_MAX = 100
HA_BRIGHTNESS_MAX = 255


def extract_value(data: dict, dotted_key: str) -> Any:
    """Extract nested JSON value using dotted path."""
    for part in dotted_key.split("."):
        try:
            data = data[part]
        except (TypeError, KeyError):
            return None

    return data


def get_idle_light_brightness(data: dict | None) -> int | None:
    """Return reported idle-light brightness on the device's 0-100 scale."""
    value = extract_value(data, "led.brightness") if data else None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return round(max(0, min(DEVICE_BRIGHTNESS_MAX, value)))


def get_idle_light_on(data: dict | None) -> bool | None:
    """Return the device's reported idle-light on/off state."""
    value = extract_value(data, "led.on") if data else None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    return None


def create_idle_light_payload(
    *,
    is_on: bool,
    current_mode: int,
    brightness: int | None = None,
) -> str:
    """Build an atomic device command for the idle light."""
    settings: dict[str, Any] = {"on": is_on, "current_mode": current_mode}
    led: dict[str, Any] = {"on": is_on}
    if brightness is not None:
        settings["rgb_info_brightness"] = str(brightness)
        led["brightness"] = brightness
    return json.dumps({"settings": settings, "led": led})


def to_ha_brightness(device_brightness: int | None) -> int | None:
    """Convert device brightness to Home Assistant's 0-255 scale."""
    if device_brightness is None:
        return None
    return round(device_brightness * HA_BRIGHTNESS_MAX / DEVICE_BRIGHTNESS_MAX)


def to_device_brightness(ha_brightness: int) -> int:
    """Convert Home Assistant brightness to the device's 1-100 scale."""
    return max(
        1,
        min(
            DEVICE_BRIGHTNESS_MAX,
            round(ha_brightness * DEVICE_BRIGHTNESS_MAX / HA_BRIGHTNESS_MAX),
        ),
    )


def get_printer_name(initial_data: dict) -> str:
    """Get printer name from initial data."""
    return extract_value(initial_data, "printer.name")


def get_device_name(initial_data: dict) -> str:
    """Get device name from initial data."""
    return f"{extract_value(initial_data, 'printer.name')} - Panda Status"


def validate_url(value: str | None) -> str:
    """Validate a WebSocket URL."""
    if value is None:
        raise vol.Invalid(const.INVALID_URL_FORMAT)

    value = vol.Coerce(str)(value)
    parsed = urlparse(value)

    if parsed.scheme not in ("ws", "wss"):
        raise vol.Invalid(const.INVALID_URL_FORMAT)

    if not parsed.netloc:
        raise vol.Invalid(const.INVALID_URL_FORMAT)

    if parsed.path.rstrip("/") != "/ws":
        raise vol.Invalid(const.INVALID_URL_FORMAT)

    return value


async def test_credentials(url: str) -> dict:
    """Validate credentials."""
    client = PandaStatusWebSocket(url=url, session=None)
    return await client.async_get_data()
