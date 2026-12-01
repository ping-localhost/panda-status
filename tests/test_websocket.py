# Copyright (c) 2025-2026 Mitchell / ping-localhost

"""Tests for the Panda Status WebSocket client."""

# ruff: noqa: S101

import asyncio
import importlib.util
from pathlib import Path
import sys
from types import ModuleType

import pytest

_EXPECTED_CONNECTION_COUNT = 4
_WEBSOCKET_TIMEOUT_SECONDS = 10


websocket_path = (
    Path(__file__).parents[1] / "custom_components" / "panda_status" / "websocket.py"
)
spec = importlib.util.spec_from_file_location(
    "panda_status_websocket_test",
    websocket_path,
)
if spec is None or spec.loader is None:
    msg = "Cannot load Panda Status WebSocket client"
    raise RuntimeError(msg)
websocket = ModuleType(spec.name)
sys.modules[spec.name] = websocket
spec.loader.exec_module(websocket)


def test_each_operation_opens_a_fresh_connection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Reads and writes each use a fresh, time-bounded WebSocket."""
    connections: list[tuple[str, dict[str, int]]] = []
    sent: list[str] = []

    class FakeSocket:
        async def recv(self) -> str:
            return '{"available": true}'

        async def send(self, payload: str) -> None:
            sent.append(payload)

    class FakeConnection:
        async def __aenter__(self) -> FakeSocket:
            return FakeSocket()

        async def __aexit__(self, *_: object) -> None:
            return None

    def fake_connect(url: str, **kwargs: int) -> FakeConnection:
        connections.append((url, kwargs))
        return FakeConnection()

    monkeypatch.setattr(websocket, "connect", fake_connect)

    async def exercise() -> None:
        client = websocket.PandaStatusWebSocket("ws://panda.example/ws")
        assert await client.async_get_data() == {"available": True}
        await client.async_send("first")
        await client.async_send_many(("second", "third"))

    asyncio.run(exercise())

    assert len(connections) == _EXPECTED_CONNECTION_COUNT
    assert all(url == "ws://panda.example/ws" for url, _ in connections)
    assert all(
        options == {"open_timeout": _WEBSOCKET_TIMEOUT_SECONDS}
        for _, options in connections
    )
    assert sent == ["first", "second", "third"]


def test_poll_waits_for_a_multi_message_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A poll cannot interrupt the two-message light command sequence."""
    first_send_started = asyncio.Event()
    release_first_send = asyncio.Event()
    connection_count = 0
    active_connections = 0
    maximum_active_connections = 0
    operation_order: list[str] = []

    class FakeSocket:
        async def recv(self) -> str:
            operation_order.append("read")
            return "{}"

        async def send(self, payload: str) -> None:
            operation_order.append(payload)
            if payload == "first":
                first_send_started.set()
                await release_first_send.wait()

    class FakeConnection:
        async def __aenter__(self) -> FakeSocket:
            nonlocal active_connections, maximum_active_connections
            active_connections += 1
            maximum_active_connections = max(
                maximum_active_connections,
                active_connections,
            )
            return FakeSocket()

        async def __aexit__(self, *_: object) -> None:
            nonlocal active_connections
            active_connections -= 1

    def fake_connect(*_: object, **__: object) -> FakeConnection:
        nonlocal connection_count
        connection_count += 1
        return FakeConnection()

    monkeypatch.setattr(websocket, "connect", fake_connect)

    async def exercise() -> None:
        client = websocket.PandaStatusWebSocket("ws://panda.example/ws")
        command = asyncio.create_task(client.async_send_many(("first", "second")))
        await first_send_started.wait()
        poll = asyncio.create_task(client.async_get_data())
        await asyncio.sleep(0)
        assert connection_count == 1
        release_first_send.set()
        await asyncio.gather(command, poll)

    asyncio.run(exercise())

    assert operation_order == ["first", "second", "read"]
    assert maximum_active_connections == 1
