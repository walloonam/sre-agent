from __future__ import annotations

import logging
from typing import Any, Dict, List

try:
    from google import genai
except Exception:  # noqa: BLE001
    genai = None

logger = logging.getLogger(__name__)


class GeminiClient:
    """Thin wrapper around google-genai SDK."""

    def __init__(self, api_key: str | None, model: str) -> None:
        self.api_key = api_key
        self.model = model
        self._client = genai.Client(api_key=api_key) if api_key and genai else None

    def available(self) -> bool:
        return self._client is not None

    async def summarize(self, facts: Dict[str, Any]) -> Dict[str, Any]:
        """Call Gemini once with structured facts."""
        if not self._client:
            raise RuntimeError("Gemini client not initialized")

        prompt = self._build_prompt(facts)
        try:
            response = await self._client.aio.models.generate_content(
                model=self.model,
                contents=[prompt],
            )
            text = response.text or ""
            return {"summary": text, "model": self.model}
        except Exception as exc:  # noqa: BLE001
            logger.exception("Gemini call failed: %s", exc)
            raise

    def _build_prompt(self, facts: Dict[str, Any]) -> str:
        lines: List[str] = [
            "You are an SRE assistant. Use only provided facts; avoid assumptions.",
            "Respond with concise summary and recommended actions.",
        ]
        lines.append(f"Facts: {facts}")
        return "\n".join(lines)
