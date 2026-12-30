"""Reproducible tools for evaluating AI self-improvement experiments."""

from .core import EvaluationResult, Experiment, ExperimentReport, run_experiment
from .providers import (
    CallableProvider,
    GenerationRequest,
    GenerationResponse,
    ModelProvider,
    ProviderRegistry,
)
from .datasets import DatasetRegistry, DatasetVersion\nfrom .records import ExperimentRecord, JsonlExperimentStore

__all__ = [
    "CallableProvider",\n    "DatasetRegistry",\n    "DatasetVersion",
    "EvaluationResult",
    "Experiment",
    "ExperimentRecord",
    "ExperimentReport",
    "GenerationRequest",
    "GenerationResponse",
    "JsonlExperimentStore",
    "ModelProvider",
    "ProviderRegistry",
    "run_experiment",
]
__version__ = "0.1.0"
