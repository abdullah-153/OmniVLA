"""Adapter Pattern for OmniVLA.

Demonstrates `OpenAIAdapter` and `AnthropicAdapter` converting two incompatible
provider SDK interfaces (`MockOpenAIClient` and `MockAnthropicClient`) into
one common `VLMProviderAdapter` interface used by `VLMEngine`.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict


# ── Incompatible Mock Provider Clients (Adaptees) ────────────────────────

class MockOpenAIClient:
    """Mock OpenAI-style client with its own method name and response shape."""

    def create_chat_completion(self, model: str, prompt: str) -> Dict[str, Any]:
        return {
            "id": "mock-openai-001",
            "model": model,
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": f"CLICK(500, 300) for '{prompt}' [via OpenAI]",
                    }
                }
            ],
        }


class MockAnthropicClient:
    """Mock Anthropic-style client with a different method name and response shape."""

    def messages_create(self, model_name: str, user_text: str) -> Dict[str, Any]:
        return {
            "id": "mock-anthropic-001",
            "model": model_name,
            "content": [
                {
                    "type": "text",
                    "text": f"CLICK(500, 300) for '{user_text}' [via Anthropic]",
                }
            ],
        }


# ── Target Interface & Concrete Adapters ─────────────────────────────────

class VLMProviderAdapter(ABC):
    """Common Target interface expected by VLMEngine."""

    @abstractmethod
    def predict_action(self, prompt: str) -> str:
        """Return a standardized action string from any underlying VLM provider."""


class OpenAIAdapter(VLMProviderAdapter):
    """Adapts MockOpenAIClient to the VLMProviderAdapter interface."""

    def __init__(self, client: MockOpenAIClient, model: str = "mock-gpt-4o") -> None:
        self._client = client
        self._model = model

    def predict_action(self, prompt: str) -> str:
        raw_response = self._client.create_chat_completion(
            model=self._model, prompt=prompt
        )
        print(f"  [OpenAIAdapter] Raw OpenAI response keys: {list(raw_response.keys())}")
        return raw_response["choices"][0]["message"]["content"]


class AnthropicAdapter(VLMProviderAdapter):
    """Adapts MockAnthropicClient to the VLMProviderAdapter interface."""

    def __init__(self, client: MockAnthropicClient, model: str = "mock-claude-3.5") -> None:
        self._client = client
        self._model = model

    def predict_action(self, prompt: str) -> str:
        raw_response = self._client.messages_create(
            model_name=self._model, user_text=prompt
        )
        print(f"  [AnthropicAdapter] Raw Anthropic response keys: {list(raw_response.keys())}")
        return raw_response["content"][0]["text"]


# ── Client Using Only the Common Interface ───────────────────────────────

class VLMEngine:
    """OmniVLA perception engine that works with any VLMProviderAdapter."""

    def __init__(self, provider: VLMProviderAdapter) -> None:
        self._provider = provider

    def set_provider(self, provider: VLMProviderAdapter) -> None:
        self._provider = provider

    def ground_task(self, prompt: str) -> str:
        # VLMEngine never knows whether OpenAI or Anthropic is underneath
        return self._provider.predict_action(prompt)
