"""Provider-neutral model interfaces and local adapters."""
from .base import GenerationRequest, GenerationResponse, ModelProvider
from .local import CallableProvider
from .registry import ProviderRegistry

__all__ = [
    "CallableProvider",
    "GenerationRequest",
    "GenerationResponse",
    "ModelProvider",
    "ProviderRegistry",
]
