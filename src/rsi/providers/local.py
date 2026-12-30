"""Local adapters that do not require a hosted service or vendor SDK."""
from __future__ import annotations

from collections.abc import Callable

from .base import GenerationRequest, GenerationResponse


class CallableProvider:
    """Adapt a researcher-owned local callable to the provider contract.

    The callable receives a GenerationRequest and must return text. This
    deliberately leaves model loading, inference, and resource controls to
    the local runtime chosen by the researcher.
    """

    def __init__(
        self,
        generate: Callable[[GenerationRequest], str],
        *,
        model: str = "local-callable",
        name: str = "local",
    ) -> None:
        if not callable(generate):
            raise TypeError("generate must be callable")
        if not name.strip() or not model.strip():
            raise ValueError("provider name and model must not be empty")
        self._generate = generate
        self._model = model
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    def generate(self, request: GenerationRequest) -> GenerationResponse:
        text = self._generate(request)
        if not isinstance(text, str):
            raise TypeError("local model callable must return a string")
        return GenerationResponse(
            text=text,
            provider=self.name,
            model=self._model,
            metadata={"execution": "local"},
        )
