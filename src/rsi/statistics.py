"""Paired statistical summaries for repeated experiment trials."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
import random
from collections.abc import Sequence
from numbers import Real
from typing import Any


@dataclass(frozen=True)
class StatisticalComparison:
    """Bootstrap summary of paired candidate-minus-baseline trial scores."""

    trials: int
    mean_difference: float
    median_difference: float
    stdev_difference: float
    confidence_level: float
    confidence_interval: tuple[float, float]
    probability_of_improvement: float
    improvements: int
    regressions: int
    ties: int

    @property
    def interval_excludes_zero(self) -> bool:
        """Whether the percentile interval is entirely above or below zero."""
        low, high = self.confidence_interval
        return low > 0.0 or high < 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _validated_scores(values: Sequence[Real], label: str) -> tuple[float, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise TypeError(f"{label} scores must be a sequence")
    if not values:
        raise ValueError(f"{label} scores must contain at least one trial")
    result = []
    for index, value in enumerate(values):
        if isinstance(value, bool) or not isinstance(value, Real):
            raise TypeError(f"{label} score {index} must be numeric")
        score = float(value)
        if not math.isfinite(score) or not 0.0 <= score <= 1.0:
            raise ValueError(f"{label} score {index} must be finite and between 0 and 1")
        result.append(score)
    return tuple(result)


def _quantile(sorted_values: list[float], probability: float) -> float:
    position = (len(sorted_values) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return sorted_values[lower]
    fraction = position - lower
    return sorted_values[lower] * (1.0 - fraction) + sorted_values[upper] * fraction


def compare_paired_trials(
    baseline_scores: Sequence[Real],
    candidate_scores: Sequence[Real],
    *,
    confidence_level: float = 0.95,
    bootstrap_samples: int = 10_000,
    seed: int = 0,
) -> StatisticalComparison:
    """Compare repeated paired trials with a seeded percentile bootstrap.

    Each baseline score must correspond to the candidate score from the same
    trial (same seed, dataset slice, and relevant conditions). The interval is
    a bootstrap percentile interval over paired differences, not a guarantee
    of significance or generalization. Use enough independent trials and
    pre-register the comparison where practical.
    """
    baseline = _validated_scores(baseline_scores, "baseline")
    candidate = _validated_scores(candidate_scores, "candidate")
    if len(baseline) != len(candidate):
        raise ValueError("baseline and candidate must have the same number of paired trials")
    if isinstance(confidence_level, bool) or not isinstance(confidence_level, Real):
        raise TypeError("confidence_level must be numeric")
    confidence_level = float(confidence_level)
    if not math.isfinite(confidence_level) or not 0.0 < confidence_level < 1.0:
        raise ValueError("confidence_level must be between 0 and 1")
    if isinstance(bootstrap_samples, bool) or not isinstance(bootstrap_samples, int):
        raise TypeError("bootstrap_samples must be an integer")
    if bootstrap_samples < 100:
        raise ValueError("bootstrap_samples must be at least 100")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an integer")

    differences = tuple(c - b for b, c in zip(baseline, candidate))
    rng = random.Random(seed)
    n = len(differences)
    bootstrap_means = []
    for _ in range(bootstrap_samples):
        bootstrap_means.append(
            math.fsum(differences[rng.randrange(n)] for _ in range(n)) / n
        )
    bootstrap_means.sort()
    tail = (1.0 - confidence_level) / 2.0
    counts = (sum(d > 0 for d in differences), sum(d < 0 for d in differences))
    return StatisticalComparison(
        trials=n,
        mean_difference=math.fsum(differences) / n,
        median_difference=__import__("statistics").median(differences),
        stdev_difference=(
            __import__("statistics").stdev(differences) if n > 1 else 0.0
        ),
        confidence_level=confidence_level,
        confidence_interval=(
            _quantile(bootstrap_means, tail),
            _quantile(bootstrap_means, 1.0 - tail),
        ),
        probability_of_improvement=sum(d > 0 for d in bootstrap_means) / bootstrap_samples,
        improvements=counts[0],
        regressions=counts[1],
        ties=n - counts[0] - counts[1],
    )
