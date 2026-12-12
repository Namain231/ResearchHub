from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from urllib.parse import urlparse

import httpx

from services.errors import LLMError

logger = logging.getLogger(__name__)

_LOCAL_HOSTS = {"127.0.0.1", "localhost", "host.docker.internal", "::1"}


class OllamaClient:
    """Talks only to the configured Ollama base URL. There is no cloud fallback."""

    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate(self, messages: list[dict], *, temperature: float, max_tokens: int) -> str:
        try:
            response = httpx.post(
                f"{self.base_url}/api/chat",
                json=self._payload(messages, temperature, max_tokens, stream=False),
                timeout=httpx.Timeout(300.0, connect=5.0),
            )
        except httpx.HTTPError as exc:
            raise self._connection_error(exc) from exc
        self._raise_for_status(response)
        try:
            body = response.json()
        except json.JSONDecodeError as exc:
            raise LLMError("Ollama returned a response that was not JSON.") from exc
        if body.get("error"):
            raise LLMError(self._model_error(str(body["error"])))
        content = str((body.get("message") or {}).get("content") or "").strip()
        if not content:
            raise LLMError("The model returned an empty answer.")
        return content

    def stream(self, messages: list[dict], *, temperature: float, max_tokens: int) -> Iterator[str]:
        try:
            with httpx.stream(
                "POST",
                f"{self.base_url}/api/chat",
                json=self._payload(messages, temperature, max_tokens, stream=True),
                timeout=httpx.Timeout(300.0, connect=5.0),
            ) as response:
                self._raise_for_status(response)
                for line in response.iter_lines():
                    if not line:
                        continue
                    try:
                        payload = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise LLMError("Ollama returned a malformed stream event.") from exc
                    if payload.get("error"):
                        raise LLMError(self._model_error(str(payload["error"])))
                    content = str((payload.get("message") or {}).get("content") or "")
                    if content:
                        yield content
                    if payload.get("done"):
                        break
        except LLMError:
            raise
        except httpx.HTTPError as exc:
            raise self._connection_error(exc) from exc

    def list_models(self) -> list[str]:
        try:
            response = httpx.get(f"{self.base_url}/api/tags", timeout=httpx.Timeout(5.0, connect=2.0))
            response.raise_for_status()
            body = response.json()
        except httpx.HTTPError as exc:
            raise self._connection_error(exc) from exc
        except json.JSONDecodeError as exc:
            raise LLMError("Ollama returned a model list that was not JSON.") from exc
        models = []
        for item in body.get("models") or []:
            name = str(item.get("name") or "").strip()
            if name:
                models.append(name)
        return models

    def _payload(self, messages: list[dict], temperature: float, max_tokens: int, *, stream: bool) -> dict:
        return {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "keep_alive": "10m",
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }

    def _raise_for_status(self, response: httpx.Response) -> None:
        if response.status_code < 400:
            return
        detail = ""
        try:
            body = response.json()
            detail = str(body.get("error") or "")
        except Exception:
            detail = ""
        if response.status_code == 404:
            raise LLMError(self._model_error(detail or "model not found"))
        raise LLMError(detail or f"Ollama returned HTTP {response.status_code}.")

    def _model_error(self, detail: str) -> str:
        lowered = detail.lower()
        if "not found" in lowered or "try pulling" in lowered:
            return (
                f"The Ollama model '{self.model}' is not installed. "
                f"From a terminal on this machine, run: ollama pull {self.model}"
            )
        return detail or f"Ollama could not run the model '{self.model}'."

    def _connection_error(self, exc: Exception) -> LLMError:
        logger.info("Ollama request to %s failed: %s", self.base_url, exc.__class__.__name__)
        return LLMError(
            f"Ollama is not reachable at {self.base_url}. "
            "Start Ollama on this machine and pull a model. ResearchHub will not call a cloud model."
        )


def ollama_host_is_local(base_url: str) -> bool:
    host = (urlparse(base_url).hostname or "").lower()
    return host in _LOCAL_HOSTS


def model_is_installed(configured: str, available: list[str]) -> bool:
    if configured in available:
        return True
    if ":" not in configured and f"{configured}:latest" in available:
        return True
    return any(name.split(":")[0] == configured for name in available)
