"""Reproducible tools for evaluating AI self-improvement experiments."""

from .core import EvaluationResult, Experiment, ExperimentReport, run_experiment
from .datasets import DatasetRegistry, DatasetVersion
from .providers import (
    CallableProvider,
    GenerationRequest,
    GenerationResponse,
    ModelProvider,
    ProviderRegistry,
)
from .records import ExperimentRecord, JsonlExperimentStore
from .statistics import StatisticalComparison, compare_paired_trials

__all__ = [
    "CallableProvider",
    "DatasetRegistry",
    "DatasetVersion",
    "EvaluationResult",
    "Experiment",
    "ExperimentRecord",
    "ExperimentReport",
    "GenerationRequest",
    "GenerationResponse",
    "JsonlExperimentStore",
    "ModelProvider",
    "ProviderRegistry",
    "StatisticalComparison",
    "compare_paired_trials",
    "run_experiment",
]
__version__ = "0.1.0"
