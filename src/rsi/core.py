"""Core experiment abstractions and validation logic."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
import statistics
import time
from collections.abc import Callable, Sequence
from numbers import Real
from typing import Any

from .statistics import StatisticalComparison, compare_paired_trials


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

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible snapshot of this report."""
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

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("experiment name must be a non-empty string")
        cases = tuple(self.cases)
        if not cases:
            raise ValueError("experiment must contain at least one case")
        object.__setattr__(self, "cases", cases)
        if not callable(self.baseline) or not callable(self.candidate):
            raise TypeError("baseline and candidate must be callable")
        if not isinstance(self.notes, str):
            raise TypeError("notes must be a string")
        for field_name, value in (
            ("acceptance_threshold", self.acceptance_threshold),
            ("minimum_score", self.minimum_score),
        ):
            if isinstance(value, bool) or not isinstance(value, Real):
                raise TypeError(f"{field_name} must be a real number")
            if not math.isfinite(float(value)):
                raise ValueError(f"{field_name} must be finite")
        if not 0.0 <= self.acceptance_threshold <= 1.0:
            raise ValueError("acceptance_threshold must be between 0 and 1")
        if not 0.0 <= self.minimum_score <= 1.0:
            raise ValueError("minimum_score must be between 0 and 1")


def _evaluate(
    name: str,
    fn: Callable[[object], float],
    cases: Sequence[object],
    minimum_score: float,
) -> EvaluationResult:
    scores: list[float] = []
    for index, case in enumerate(cases):
        try:
            raw_score = fn(case)
        except Exception as exc:
            raise RuntimeError(f"{name} failed on case {index}: {exc}") from exc
        if isinstance(raw_score, bool) or not isinstance(raw_score, Real):
            raise TypeError(f"{name} returned a non-numeric score on case {index}")
        score = float(raw_score)
        if not math.isfinite(score):
            raise ValueError(f"{name} returned a non-finite score on case {index}")
        if not 0.0 <= score <= 1.0:
            raise ValueError(
                f"{name} score on case {index} must be between 0 and 1"
            )
        scores.append(score)

    mean = statistics.fmean(scores)
    stdev = statistics.stdev(scores) if len(scores) > 1 else 0.0
    return EvaluationResult(
        name=name,
        scores=tuple(scores),
        mean=mean,
        stdev=stdev,
        passed=mean >= minimum_score,
    )


def run_experiment(experiment: Experiment) -> ExperimentReport:
    """Compare baseline and candidate on the exact same ordered cases."""
    if not isinstance(experiment, Experiment):
        raise TypeError("experiment must be an Experiment instance")
    started = time.perf_counter()
    baseline = _evaluate(
        "baseline", experiment.baseline, experiment.cases, experiment.minimum_score
    )
    candidate = _evaluate(
        "candidate", experiment.candidate, experiment.cases, experiment.minimum_score
    )
    improvement = candidate.mean - baseline.mean
    return ExperimentReport(
        experiment_name=experiment.name,
        baseline=baseline,
        candidate=candidate,
        improvement=improvement,
        accepted=(
            candidate.passed and improvement >= experiment.acceptance_threshold
        ),
        acceptance_threshold=experiment.acceptance_threshold,
        notes=experiment.notes,
        duration_seconds=time.perf_counter() - started,
    )


@dataclass(frozen=True)
class RepeatedExperimentReport:
    """Paired trial reports and a statistical summary across explicit seeds."""

    experiment_name: str
    seeds: tuple[int, ...]
    trials: tuple[ExperimentReport, ...]
    comparison: StatisticalComparison

    def to_dict(self) -> dict[str, Any]:
        return {
            "experiment_name": self.experiment_name,
            "seeds": list(self.seeds),
            "trials": [trial.to_dict() for trial in self.trials],
            "comparison": self.comparison.to_dict(),
        }


def run_repeated_trials(
    experiment_factory: Callable[[int], Experiment],
    seeds: Sequence[int],
    *,
    confidence_level: float = 0.95,
    bootstrap_samples: int = 10_000,
    bootstrap_seed: int = 0,
) -> RepeatedExperimentReport:
    """Run paired baseline/candidate experiments for explicit, unique seeds.

    The factory must apply each supplied seed to every stochastic component
    that should be controlled (model sampling, data ordering, and so on).
    Each returned Experiment compares its baseline and candidate on identical
    cases. Trial means are compared as paired observations. This helper does
    not seed global RNGs or provider runtimes on the caller's behalf.
    """
    if not callable(experiment_factory):
        raise TypeError("experiment_factory must be callable")
    if isinstance(seeds, (str, bytes)) or not isinstance(seeds, Sequence):
        raise TypeError("seeds must be a sequence of integers")
    normalized_seeds = tuple(seeds)
    if not normalized_seeds:
        raise ValueError("at least one trial seed is required")
    if any(isinstance(seed, bool) or not isinstance(seed, int) for seed in normalized_seeds):
        raise TypeError("trial seeds must be integers")
    if len(set(normalized_seeds)) != len(normalized_seeds):
        raise ValueError("trial seeds must be unique")

    reports: list[ExperimentReport] = []
    experiment_name: str | None = None
    for seed in normalized_seeds:
        experiment = experiment_factory(seed)
        if not isinstance(experiment, Experiment):
            raise TypeError("experiment_factory must return an Experiment")
        if experiment_name is None:
            experiment_name = experiment.name
        elif experiment.name != experiment_name:
            raise ValueError("all repeated trials must use the same experiment name")
        reports.append(run_experiment(experiment))

    comparison = compare_paired_trials(
        [trial.baseline.mean for trial in reports],
        [trial.candidate.mean for trial in reports],
        confidence_level=confidence_level,
        bootstrap_samples=bootstrap_samples,
        seed=bootstrap_seed,
    )
    return RepeatedExperimentReport(
        experiment_name=experiment_name or "",
        seeds=normalized_seeds,
        trials=tuple(reports),
        comparison=comparison,
    )
