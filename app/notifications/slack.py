import logging
from typing import Any, Dict

import httpx

logger = logging.getLogger(__name__)


class SlackNotifier:
    """Send notifications to Slack via incoming webhook."""

    def __init__(self, webhook_url: str | None) -> None:
        self.webhook_url = webhook_url

    def enabled(self) -> bool:
        return bool(self.webhook_url)

    async def send(self, payload: Dict[str, Any]) -> None:
        if not self.webhook_url:
            return
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(self.webhook_url, json=payload)
                resp.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Slack notification failed: %s", exc)
