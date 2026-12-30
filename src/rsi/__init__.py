"""Tools for evaluating and orchestrating recursive self-improvement."""

from .core import (
    EvaluationResult,
    Experiment,
    ExperimentReport,
    RepeatedExperimentReport,
    run_experiment,
    run_repeated_trials,
)
from .datasets import DatasetRegistry, DatasetVersion
from .providers import (
    CallableProvider,
    GenerationRequest,
    GenerationResponse,
    ModelProvider,
    ProviderRegistry,
)
from .records import ExperimentRecord, JsonlExperimentStore
from .self_improvement import (
    CapabilityAssessment,
    CycleJournal,
    CycleResult,
    ImprovementProposal,
    run_improvement_cycle,
)
from .statistics import StatisticalComparison, compare_paired_trials

__all__ = [
    "CallableProvider",
    "CapabilityAssessment",
    "CycleJournal",
    "CycleResult",
    "DatasetRegistry",
    "DatasetVersion",
    "EvaluationResult",
    "Experiment",
    "ExperimentRecord",
    "ExperimentReport",
    "GenerationRequest",
    "GenerationResponse",
    "ImprovementProposal",
    "JsonlExperimentStore",
    "ModelProvider",
    "ProviderRegistry",
    "RepeatedExperimentReport",
    "StatisticalComparison",
    "compare_paired_trials",
    "run_experiment",
    "run_improvement_cycle",
    "run_repeated_trials",
]
__version__ = "0.1.0"
