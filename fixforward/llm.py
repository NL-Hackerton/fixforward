"""OpenAI-compatible chat client with token accounting and JSON-schema answers (AD-4)."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0
    latency_ms: int = 0

    def add(self, other: "Usage") -> None:
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens
        self.calls += other.calls
        self.latency_ms += other.latency_ms


@dataclass
class Completion:
    text: str
    usage: Usage
    model: str


class ChatBackend(Protocol):
    async def complete(self, messages: list[dict[str, str]], *, model: str, json_mode: bool,
                       max_tokens: int) -> Completion: ...


class OpenAIBackend:
    def __init__(self, base_url: str, api_key: str, reasoning_effort: str | None = None):
        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(base_url=base_url, api_key=api_key or "not-set", max_retries=3, timeout=180)
        self.reasoning_effort = reasoning_effort

    async def complete(self, messages, *, model, json_mode, max_tokens) -> Completion:
        kwargs: dict[str, Any] = {"model": model, "messages": messages, "temperature": 0,
                                  "max_completion_tokens": max_tokens}
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        if self.reasoning_effort:
            kwargs["reasoning_effort"] = self.reasoning_effort
        started = time.perf_counter()
        resp = await self._client.chat.completions.create(**kwargs)
        latency = int((time.perf_counter() - started) * 1000)
        usage = resp.usage
        return Completion(
            text=resp.choices[0].message.content or "",
            usage=Usage(
                input_tokens=getattr(usage, "prompt_tokens", 0) or 0,
                output_tokens=getattr(usage, "completion_tokens", 0) or 0,
                calls=1,
                latency_ms=latency,
            ),
            model=resp.model or model,
        )


class SchemaError(RuntimeError):
    """The model did not return JSON matching the schema after one retry."""


class LLM:
    def __init__(self, backend: ChatBackend, model: str):
        self.backend = backend
        self.model = model

    async def structured(self, system: str, user: str, schema: type[T], *, max_tokens: int = 1200) -> tuple[T, Usage]:
        """Ask for a JSON object matching `schema`; retry once with the validation error."""
        spec = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        messages = [
            {"role": "system", "content": f"{system}\n\nReply with one JSON object that matches this JSON Schema:\n{spec}"},
            {"role": "user", "content": user},
        ]
        total = Usage()
        last_error = ""
        for _ in range(3):
            completion = await self.backend.complete(messages, model=self.model, json_mode=True, max_tokens=max_tokens)
            total.add(completion.usage)
            try:
                return schema.model_validate_json(_strip_fences(completion.text)), total
            except ValidationError as exc:
                last_error = str(exc)[:800]
                messages = messages + [
                    {"role": "assistant", "content": completion.text},
                    {"role": "user", "content": f"That JSON did not match the schema: {last_error}. Reply again with corrected JSON only."},
                ]
        raise SchemaError(last_error)


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text
        if text.endswith("```"):
            text = text[: -3]
    return text.strip()
