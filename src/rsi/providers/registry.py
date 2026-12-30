"""Explicit registry for interchangeable model providers."""
from __future__ import annotations

from .base import ModelProvider


class ProviderRegistry:
    """Register providers by stable name; no provider is selected implicitly."""

    def __init__(self) -> None:
        self._providers: dict[str, ModelProvider] = {}

    def register(self, provider: ModelProvider, *, replace: bool = False) -> None:
        name = provider.name
        if not isinstance(name, str) or not name.strip():
            raise ValueError("provider name must be a non-empty string")
        if not callable(getattr(provider, "generate", None)):
            raise TypeError("provider must implement generate(request)")
        if name in self._providers and not replace:
            raise ValueError(f"provider already registered: {name}")
        self._providers[name] = provider

    def get(self, name: str) -> ModelProvider:
        try:
            return self._providers[name]
        except KeyError as exc:
            raise KeyError(f"unknown provider: {name}") from exc

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._providers))
