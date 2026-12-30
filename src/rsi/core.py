"""Core experiment abstractions and validation logic."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from typing import Callable, Sequence
import math, statistics, time

@dataclass(frozen=True)
class EvaluationResult:
    name: str
    scores: tuple[float, ...]
    mean: float
    stdev: float
    passed: bool

@dataclass(frozen=True)
class ExperimentReport:
    experiment_name: str
    baseline: EvaluationResult
    candidate: EvaluationResult
    improvement: float
    accepted: bool
    acceptance_threshold: float
    notes: str
    duration_seconds: float
    def to_dict(self) -> dict:
        return asdict(self)

@dataclass(frozen=True)
class Experiment:
    name: str
    cases: tuple[object, ...]
    baseline: Callable[[object], float]
    candidate: Callable[[object], float]
    acceptance_threshold: float = 0.0
    minimum_score: float = 0.0
    notes: str = ""
    def __post_init__(self):
        if not self.name.strip(): raise ValueError("experiment name must not be empty")
        if not self.cases: raise ValueError("experiment must contain at least one case")
        if not math.isfinite(self.acceptance_threshold): raise ValueError("acceptance_threshold must be finite")
        if not math.isfinite(self.minimum_score): raise ValueError("minimum_score must be finite")

def _evaluate(name: str, fn: Callable[[object], float], cases: Sequence[object], minimum_score: float) -> EvaluationResult:
    scores=[]
    for index, case in enumerate(cases):
        try: score=float(fn(case))
        except Exception as exc: raise RuntimeError(f"{name} failed on case {index}: {exc}") from exc
        if not math.isfinite(score): raise ValueError(f"{name} returned a non-finite score on case {index}")
        if not 0.0 <= score <= 1.0: raise ValueError(f"{name} score on case {index} must be between 0 and 1")
        scores.append(score)
    mean=statistics.fmean(scores)
    stdev=statistics.stdev(scores) if len(scores)>1 else 0.0
    return EvaluationResult(name,tuple(scores),mean,stdev,mean>=minimum_score)

def run_experiment(experiment: Experiment) -> ExperimentReport:
    """Compare baseline and candidate on identical cases."""
    started=time.perf_counter()
    baseline=_evaluate("baseline",experiment.baseline,experiment.cases,experiment.minimum_score)
    candidate=_evaluate("candidate",experiment.candidate,experiment.cases,experiment.minimum_score)
    improvement=candidate.mean-baseline.mean
    return ExperimentReport(experiment.name,baseline,candidate,improvement,
        candidate.passed and improvement>=experiment.acceptance_threshold,
        experiment.acceptance_threshold,experiment.notes,time.perf_counter()-started)
