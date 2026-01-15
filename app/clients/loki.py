from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

import httpx


logger = logging.getLogger(__name__)


class LokiClient:
    """Lightweight Loki HTTP API client."""

    def __init__(self, base_url: str, timeout: float = 8.0, retries: int = 2) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retries = retries

    async def query_range(
        self,
        query: str,
        start: str,
        end: str,
        limit: int = 200,
        direction: str = "BACKWARD",
    ) -> Dict[str, Any]:
        url = f"{self.base_url}/loki/api/v1/query_range"
        params = {"query": query, "start": start, "end": end, "limit": limit, "direction": direction}
        last_exc: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(url, params=params)
                    response.raise_for_status()
                    return response.json()
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                logger.warning("Loki request failed (attempt %s): %s", attempt + 1, exc)
                await asyncio.sleep(0.5 * (attempt + 1))
        assert last_exc
        raise last_exc
