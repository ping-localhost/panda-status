# Copyright (c) 2025-2026 Mitchell / ping-localhost

"""Tests for coordinator recovery from transient device failures."""

# ruff: noqa: S101, SLF001

import asyncio
import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

package_dir = Path(__file__).parents[1] / "custom_components" / "panda_status"
package = ModuleType("custom_components.panda_status")
package.__path__ = [str(package_dir)]
sys.modules["custom_components.panda_status"] = package


class _FakeDataUpdateCoordinator:
    @property
    def data(self) -> dict | None:
        return self._data


class ConfigEntryNotReadyError(Exception):
    """Stub Home Assistant setup error."""


class UpdateFailedError(Exception):
    """Stub Home Assistant coordinator error."""


def _load_module(module_name: str, path: Path) -> ModuleType:
    """Load an integration module from its source file."""
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        msg = f"Cannot load {module_name}"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


_load_module("custom_components.panda_status.const", package_dir / "const.py")
websocket_module = _load_module(
    "custom_components.panda_status.websocket",
    package_dir / "websocket.py",
)


def _load_coordinator_module() -> ModuleType:
    """Load the coordinator against small Home Assistant stubs."""
    homeassistant = ModuleType("homeassistant")
    homeassistant.__path__ = []
    exceptions = ModuleType("homeassistant.exceptions")
    helpers = ModuleType("homeassistant.helpers")
    helpers.__path__ = []
    update_coordinator = ModuleType("homeassistant.helpers.update_coordinator")
    exceptions.ConfigEntryNotReady = ConfigEntryNotReadyError
    update_coordinator.DataUpdateCoordinator = _FakeDataUpdateCoordinator
    update_coordinator.UpdateFailed = UpdateFailedError
    modules = {
        "homeassistant": homeassistant,
        "homeassistant.exceptions": exceptions,
        "homeassistant.helpers": helpers,
        "homeassistant.helpers.update_coordinator": update_coordinator,
    }
    previous_modules = {name: sys.modules.get(name) for name in modules}
    sys.modules.update(modules)
    try:
        return _load_module(
            "custom_components.panda_status.coordinator_test",
            package_dir / "coordinator.py",
        )
    finally:
        for name, previous_module in previous_modules.items():
            if previous_module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous_module


coordinator_module = _load_coordinator_module()


class _FakeClient:
    def __init__(self, responses: list[object]) -> None:
        self._responses = iter(responses)

    async def async_get_data(self) -> dict:
        response = next(self._responses)
        if isinstance(response, BaseException):
            raise response
        return response


def _create_coordinator(client: _FakeClient, data: dict | None) -> Any:
    """Create a coordinator without initializing Home Assistant."""
    coordinator = object.__new__(coordinator_module.PandaStatusDataUpdateCoordinator)
    coordinator.config_entry = SimpleNamespace(
        runtime_data=SimpleNamespace(client=client)
    )
    coordinator._data = data
    coordinator._consecutive_update_failures = 0
    coordinator._last_update_used_cached_data = False
    return coordinator


def test_retains_data_until_repeated_poll_failures() -> None:
    """Keep the last snapshot for two failures, then report a persistent outage."""
    cached_data = {"led": {"on": True}}
    error = websocket_module.PandaStatusWebsocketCommunicationError("offline")
    coordinator = _create_coordinator(
        _FakeClient([error, error, error]),
        cached_data,
    )

    async def exercise() -> None:
        assert await coordinator._async_update_data() is cached_data
        assert coordinator._last_update_used_cached_data is True
        assert await coordinator._async_update_data() is cached_data
        with pytest.raises(coordinator_module.UpdateFailed):
            await coordinator._async_update_data()

    asyncio.run(exercise())


def test_first_failed_update_requests_setup_retry() -> None:
    """Do not hide a failure before any device snapshot has been received."""
    error = websocket_module.PandaStatusWebsocketCommunicationError("offline")
    coordinator = _create_coordinator(_FakeClient([error]), None)

    async def exercise() -> None:
        with pytest.raises(coordinator_module.ConfigEntryNotReady):
            await coordinator._async_update_data()

    asyncio.run(exercise())
