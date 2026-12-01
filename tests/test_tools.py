# Copyright (c) 2025-2026 Mitchell / ping-localhost

"""Tests for Panda Status helper functions."""

# ruff: noqa: S101

import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType

import pytest
import voluptuous as vol


def _load_integration_module(module_name: str, path: Path) -> ModuleType:
    """Load an integration module without importing Home Assistant."""
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        msg = f"Cannot load {module_name}"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


package_dir = Path(__file__).parents[1] / "custom_components" / "panda_status"
package = ModuleType("custom_components.panda_status")
package.__path__ = [str(package_dir)]
sys.modules["custom_components.panda_status"] = package
_load_integration_module(
    "custom_components.panda_status.const",
    package_dir / "const.py",
)
_load_integration_module(
    "custom_components.panda_status.websocket",
    package_dir / "websocket.py",
)
tools = _load_integration_module(
    "custom_components.panda_status.tools",
    package_dir / "tools.py",
)


def test_accepts_ws_url() -> None:
    """Accept a WebSocket URL ending in /ws."""
    assert tools.validate_url("ws://192.168.0.33/ws") == "ws://192.168.0.33/ws"


def test_accepts_wss_url() -> None:
    """Accept a secure WebSocket URL ending in /ws."""
    assert tools.validate_url("wss://panda.example/ws") == "wss://panda.example/ws"


def test_rejects_http_url() -> None:
    """Reject a non-WebSocket URL."""
    with pytest.raises(vol.Invalid):
        tools.validate_url("http://192.168.0.33/ws")


def test_rejects_missing_host() -> None:
    """Reject a WebSocket URL without a host."""
    with pytest.raises(vol.Invalid):
        tools.validate_url("ws:///ws")


def test_rejects_wrong_path() -> None:
    """Reject a WebSocket URL that does not end in /ws."""
    with pytest.raises(vol.Invalid):
        tools.validate_url("ws://192.168.0.33/")


def test_extracts_nested_value() -> None:
    """Extract a dotted nested value."""
    data = {"printer": {"name": "Bambu Lab"}}
    assert tools.extract_value(data, "printer.name") == "Bambu Lab"


def test_returns_none_for_missing_value() -> None:
    """Return None when a nested value is missing."""
    assert tools.extract_value({}, "printer.name") is None


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ({"led": {"brightness": 0}}, 0),
        ({"led": {"brightness": 50}}, 50),
        ({"led": {"brightness": 100}}, 100),
        ({"led": {"brightness": 120}}, 100),
        ({"led": {"brightness": -2}}, 0),
        ({"led": {"brightness": "50"}}, None),
    ],
)
def test_get_idle_light_brightness(data: dict, expected: int | None) -> None:
    """Parse and bound the device's reported idle-light brightness."""
    assert tools.get_idle_light_brightness(data) == expected


@pytest.mark.parametrize(
    ("device_brightness", "ha_brightness", "restored_device_brightness"),
    [(0, 0, 1), (50, 128, 50), (100, 255, 100)],
)
def test_brightness_conversions(
    device_brightness: int,
    ha_brightness: int,
    restored_device_brightness: int,
) -> None:
    """Convert brightness between device and Home Assistant scales."""
    assert tools.to_ha_brightness(device_brightness) == ha_brightness
    assert tools.to_device_brightness(ha_brightness) == restored_device_brightness


def test_brightness_conversion_handles_missing_device_value() -> None:
    """Represent missing device brightness as unknown."""
    assert tools.to_ha_brightness(None) is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [(False, False), (True, True), (0, False), (1, True), (None, None), (2, None)],
)
def test_get_idle_light_on(value: object, expected: object) -> None:
    """Read the device's explicit on/off field."""
    assert tools.get_idle_light_on({"led": {"on": value}}) is expected


def test_idle_light_payload_keeps_power_and_brightness_together() -> None:
    """Write power and optional brightness as one atomic message."""
    assert json.loads(
        tools.create_idle_light_payload(is_on=True, current_mode=1, brightness=50)
    ) == {
        "settings": {
            "on": True,
            "current_mode": 1,
            "rgb_info_brightness": "50",
        },
        "led": {"on": True, "brightness": 50},
    }


def test_idle_light_power_payload_preserves_brightness() -> None:
    """Leave brightness unchanged when only toggling power."""
    assert json.loads(tools.create_idle_light_payload(is_on=False, current_mode=1)) == {
        "settings": {"on": False, "current_mode": 1},
        "led": {"on": False},
    }
