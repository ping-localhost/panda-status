# Copyright (c) 2025-2026 Mitchell / ping-localhost

"""WebSocket Client."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import TYPE_CHECKING

from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

if TYPE_CHECKING:
    from collections.abc import Sequence


_LOGGER = logging.getLogger(__name__)
_WEBSOCKET_TIMEOUT_SECONDS = 10


class PandaStatusWebsocketError(Exception):
    """Exception to indicate a general WebSocket error."""


class PandaStatusWebsocketTimeoutError(
    PandaStatusWebsocketError,
):
    """Exception to indicate a timeout error."""


class PandaStatusWebsocketCommunicationError(
    PandaStatusWebsocketError,
):
    """Exception to indicate a communication error."""


class PandaStatusWebSocket:
    """WebSocket Client for Panda Status."""

    def __init__(self, url: str) -> None:
        """
        Initialize the WebSocket client.

        Args:
            url: The WebSocket URL.

        """
        self._url = url
        self._operation_lock = asyncio.Lock()

    async def async_get_data(self) -> dict:
        """
        Fetch data from the WebSocket.

        Returns:
            Parsed JSON data from the WebSocket.

        Raises:
            PandaStatusWebsocketError: If JSON is invalid or connection fails.

        """
        async with self._operation_lock:
            try:
                async with asyncio.timeout(_WEBSOCKET_TIMEOUT_SECONDS):
                    async with connect(
                        self._url,
                        open_timeout=_WEBSOCKET_TIMEOUT_SECONDS,
                    ) as websocket:
                        data = json.loads(await websocket.recv())
            except TimeoutError as e:
                msg = f"Timeout error getting data - {e}"
                raise PandaStatusWebsocketTimeoutError(msg) from e
            except (OSError, WebSocketException, TypeError) as e:
                msg = f"Communication error - {e}"
                raise PandaStatusWebsocketCommunicationError(msg) from e
            except json.JSONDecodeError as e:
                msg = f"Invalid JSON data payload - {e}"
                raise PandaStatusWebsocketError(msg) from e

        _LOGGER.debug("Latest data received: %s", json.dumps(data))

        return data

    async def async_send(self, payload: str) -> None:
        """
        Send a payload to the WebSocket.

        Args:
            payload: The string payload to send.

        Raises:
            PandaStatusWebsocketCommunicationError: On communication errors.
            PandaStatusWebsocketError: On unexpected errors.

        """
        async with self._operation_lock:
            await self._async_send_locked(payload)

    async def async_send_many(self, payloads: Sequence[str]) -> None:
        """Send multiple payloads without allowing a poll between them."""
        async with self._operation_lock:
            for payload in payloads:
                await self._async_send_locked(payload)

    async def _async_send_locked(self, payload: str) -> None:
        """Send one payload while the operation lock is held."""
        try:
            _LOGGER.debug("Sending payload: %s", payload)
            async with asyncio.timeout(_WEBSOCKET_TIMEOUT_SECONDS):
                async with connect(
                    self._url,
                    open_timeout=_WEBSOCKET_TIMEOUT_SECONDS,
                ) as websocket:
                    await websocket.send(payload)
                    _LOGGER.debug("Payload sent: %s", payload)
        except TimeoutError as e:
            msg = f"Timeout error sending payload - {e}"
            raise PandaStatusWebsocketCommunicationError(msg) from e
        except (OSError, WebSocketException, TypeError) as e:
            msg = f"Communication error - {e}"
            raise PandaStatusWebsocketCommunicationError(msg) from e
