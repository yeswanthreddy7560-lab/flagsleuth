from __future__ import annotations

import json
from typing import Any

import httpx

from app.config import Settings

DEFAULT_OPENAI_BASE = "https://api.openai.com/v1"
DEFAULT_ANTHROPIC_BASE = "https://api.anthropic.com/v1"
DEFAULT_TIMEOUT_SECONDS = 18.0


class LLMError(RuntimeError):
    """The optional LLM call failed. The deterministic engine is unaffected."""


def _extract_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise LLMError("The model did not return a JSON object.")
    try:
        payload = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise LLMError("The model returned malformed JSON.") from exc
    if not isinstance(payload, dict):
        raise LLMError("The model returned JSON that is not an object.")
    return payload


def complete_json(
    settings: Settings,
    *,
    system_prompt: str,
    user_prompt: str,
) -> dict[str, Any]:
    """Call the configured LLM and return a JSON object.

    This is deliberately optional. Any failure raises LLMError and the caller
    falls back to the deterministic narrative.
    """
    if not settings.llm_configured:
        raise LLMError("No LLM is configured.")

    provider = settings.llm_provider
    api_key = settings.llm_api_key
    model = settings.llm_model

    if provider == "anthropic":
        base_url = (settings.llm_base_url or DEFAULT_ANTHROPIC_BASE).rstrip("/")
        url = f"{base_url}/messages"
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        body = {
            "model": model,
            "max_tokens": 900,
            "temperature": 0,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
    else:
        if provider == "openai_compatible":
            if not settings.llm_base_url:
                raise LLMError("LLM_BASE_URL is required for openai_compatible.")
            base_url = settings.llm_base_url.rstrip("/")
        else:
            base_url = (settings.llm_base_url or DEFAULT_OPENAI_BASE).rstrip("/")
        url = f"{base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "content-type": "application/json",
        }
        body = {
            "model": model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

    try:
        with httpx.Client(timeout=httpx.Timeout(DEFAULT_TIMEOUT_SECONDS)) as client:
            response = client.post(url, headers=headers, json=body)
    except httpx.HTTPError as exc:
        raise LLMError(f"The LLM endpoint could not be reached ({type(exc).__name__}).") from exc

    if response.status_code >= 400:
        raise LLMError(f"The LLM endpoint returned HTTP {response.status_code}.")

    try:
        payload = response.json()
    except ValueError as exc:
        raise LLMError("The LLM endpoint returned a non-JSON response.") from exc

    if provider == "anthropic":
        blocks = payload.get("content") or []
        text = "".join(
            block.get("text", "")
            for block in blocks
            if isinstance(block, dict) and block.get("type") == "text"
        )
    else:
        choices = payload.get("choices") or []
        if not choices:
            raise LLMError("The LLM response contained no choices.")
        message = choices[0].get("message") or {}
        text = message.get("content") or ""

    if not isinstance(text, str) or not text.strip():
        raise LLMError("The LLM response was empty.")

    return _extract_json(text)
