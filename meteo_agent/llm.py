from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

import requests


DEFAULT_CHAT_COMPLETIONS_URL = os.getenv("METEOAGENT_LLM_ENDPOINT", "")
DEFAULT_MODEL_NAME = os.getenv("METEOAGENT_MODEL_NAME", "gpt-4o-mini")


@dataclass
class LLMResult:
    text: str
    used_llm: bool
    model: str
    endpoint: str


class ChatCompletionsClient:
    """OpenAI-compatible Chat Completions client.

    Token can be supplied by the frontend for one request. It is not persisted.
    If omitted, METEOAGENT_LLM_API_KEY or OPENAI_API_KEY is used as a local fallback.
    """

    def __init__(
        self,
        token: str | None = None,
        model: str = DEFAULT_MODEL_NAME,
        endpoint: str = DEFAULT_CHAT_COMPLETIONS_URL,
        timeout: int = 60,
        trust_env_proxy: bool = False,
    ):
        self.model = model
        self.endpoint = endpoint
        self.token = (token or os.getenv("METEOAGENT_LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
        self.timeout = timeout
        self.session = requests.Session()
        self.session.trust_env = trust_env_proxy

    @property
    def available(self) -> bool:
        return bool(self.token and self.endpoint)

    @property
    def endpoint_label(self) -> str:
        return "configured" if self.endpoint else "missing"

    def _post(self, messages: list[dict[str, str]], response_format: dict[str, Any] | None = None) -> dict:
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
        }
        if response_format:
            payload["response_format"] = response_format

        response = self.session.post(self.endpoint, headers=headers, json=payload, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def _extract_text(response: dict) -> str:
        choices = response.get("choices") or []
        if not choices:
            return ""
        message = choices[0].get("message") or {}
        content = message.get("content", "")
        if isinstance(content, list):
            return "".join(part.get("text", "") if isinstance(part, dict) else str(part) for part in content)
        return str(content)

    def complete_json(self, system: str, user: str, fallback: dict) -> dict:
        if not self.available:
            return fallback
        try:
            response = self._post(
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                response_format={"type": "json_object"},
            )
            text = self._extract_text(response)
            return json.loads(text)
        except Exception as exc:
            result = dict(fallback)
            result["_llm_error"] = "LLM request failed; check endpoint/key configuration."
            return result

    def complete_text(self, system: str, user: str, fallback: str) -> LLMResult:
        if not self.available:
            return LLMResult(text=fallback, used_llm=False, model=self.model, endpoint=self.endpoint_label)
        try:
            response = self._post(
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            text = self._extract_text(response).strip()
            return LLMResult(text=text or fallback, used_llm=True, model=self.model, endpoint=self.endpoint_label)
        except Exception as exc:
            text = f"{fallback}\n\nLLM 调用失败，已使用规则版本。请检查 endpoint/key 配置。"
            return LLMResult(text=text, used_llm=False, model=self.model, endpoint=self.endpoint_label)
