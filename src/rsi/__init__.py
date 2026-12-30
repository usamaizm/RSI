"""Reproducible tools for evaluating AI self-improvement experiments."""

from .core import EvaluationResult, Experiment, ExperimentReport, run_experiment
from .providers import CallableProvider, GenerationRequest, GenerationResponse, ModelProvider, ProviderRegistry

__all__ = ["CallableProvider", "EvaluationResult", "Experiment", "ExperimentReport", "GenerationRequest", "GenerationResponse", "ModelProvider", "ProviderRegistry", "run_experiment"]
__version__ = "0.1.0"
