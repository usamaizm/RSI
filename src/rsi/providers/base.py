"""Provider-neutral model request and response contracts."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Protocol


@dataclass(frozen=True)
class GenerationRequest:
    """A model input independent of any vendor-specific API."""

    prompt: str
    system_prompt: str | None = None
    metadata: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.prompt, str) or not self.prompt.strip():
            raise ValueError("prompt must be a non-empty string")
        if self.system_prompt is not None and not isinstance(self.system_prompt, str):
            raise TypeError("system_prompt must be a string or None")


@dataclass(frozen=True)
class GenerationResponse:
    """Generated text plus attribution needed to reproduce an experiment."""

    text: str
    provider: str
    model: str
    metadata: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.text, str):
            raise TypeError("response text must be a string")
        if not self.provider.strip() or not self.model.strip():
            raise ValueError("provider and model identifiers must not be empty")


class ModelProvider(Protocol):
    """Structural interface implemented by local and hosted model adapters."""

    @property
    def name(self) -> str:
        """Stable provider identifier."""

    def generate(self, request: GenerationRequest) -> GenerationResponse:
        """Generate a response or raise a provider-specific exception."""
