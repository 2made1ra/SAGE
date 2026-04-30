import json
import re

import httpx

from app.config import settings
from app.logging import get_logger

log = get_logger(__name__)


class LLMError(RuntimeError):
    pass


class LMStudioClient:
    """Thin async client for LM Studio's OpenAI-compatible /v1/chat/completions."""

    def __init__(self, base_url: str | None = None, model: str | None = None) -> None:
        self.base_url = (base_url or settings.lm_studio_url).rstrip("/")
        self.model = model or settings.lm_studio_model
        self.timeout = settings.lm_studio_timeout

    async def chat(
        self,
        system: str,
        user: str,
        *,
        temperature: float = 0.1,
    ) -> str:
        payload: dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "stream": False,
        }
        url = f"{self.base_url}/v1/chat/completions"
        async with httpx.AsyncClient(timeout=self.timeout) as http:
            try:
                resp = await http.post(url, json=payload)
            except httpx.HTTPError as e:
                raise LLMError(f"LM Studio request failed: {e}") from e
        if resp.status_code >= 400:
            raise LLMError(f"LM Studio HTTP {resp.status_code}: {resp.text[:300]}")
        data = resp.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as e:
            raise LLMError(f"Unexpected LM Studio response shape: {data}") from e

    async def chat_json(self, system: str, user: str) -> dict:
        # Do NOT send response_format — most local models (incl. Gemma) reject it.
        # Rely on the strict prompt + loose parser instead.
        raw = await self.chat(system, user)
        log.debug("LLM raw response (first 500): %s", raw[:500])
        return _parse_json_loose(raw)


_JSON_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_FIRST_OBJECT = re.compile(r"\{.*\}", re.DOTALL)


def _parse_json_loose(raw: str) -> dict:
    """Parse JSON tolerantly: strip markdown fences, fall back to first {...} block."""
    raw = raw.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    m = _JSON_FENCE.search(raw)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    m = _FIRST_OBJECT.search(raw)
    if m:
        return json.loads(m.group(0))
    raise LLMError(f"Could not parse JSON from LLM response: {raw[:300]}")
