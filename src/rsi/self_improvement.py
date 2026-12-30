"""Bounded, auditable recursive self-improvement cycle orchestration.

A cycle proposes a candidate, evaluates it against an unchanged baseline under
paired seeds, and promotes it only after evidence gates and explicit approval.
Candidate construction and promotion are injected capabilities; this module
never edits the running process or repository itself.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import statistics
from typing import Any, Callable, Protocol

from .core import Experiment, RepeatedExperimentReport, run_experiment, run_repeated_trials


@dataclass(frozen=True)
class CapabilityAssessment:
    """Evidence supplied to an improvement proposer before it creates a candidate."""

    objective: str
    baseline_mean: float
    baseline_stdev: float
    trial_count: int
    weaknesses: tuple[str, ...] = ()


@dataclass(frozen=True)
class ImprovementProposal:
    """A falsifiable candidate change supplied by a proposer."""

    name: str
    hypothesis: str
    objective: str
    candidate: Callable[[object], float]
    expected_improvement: float = 0.0
    risk: str = "unknown"
    scope: str = "evaluation-only"
    evidence: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field_name in ("name", "hypothesis", "objective", "risk", "scope"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if not callable(self.candidate):
            raise TypeError("candidate must be callable")
        if isinstance(self.expected_improvement, bool) or not isinstance(
            self.expected_improvement, (int, float)
        ):
            raise TypeError("expected_improvement must be numeric")
        if not 0.0 <= float(self.expected_improvement) <= 1.0:
            raise ValueError("expected_improvement must be between 0 and 1")
        evidence = tuple(self.evidence)
        if any(not isinstance(item, str) or not item.strip() for item in evidence):
            raise ValueError("evidence must contain non-empty strings")
        object.__setattr__(self, "evidence", evidence)


class ImprovementProposer(Protocol):
    """Backend contract for discovering and proposing a candidate improvement."""

    def __call__(self, assessment: CapabilityAssessment) -> ImprovementProposal:
        ...


@dataclass(frozen=True)
class CycleResult:
    """Immutable result of one propose/evaluate/gate/promote cycle."""

    cycle_name: str
    proposal: ImprovementProposal
    assessment: CapabilityAssessment
    evaluation: RepeatedExperimentReport
    evidence_gate_passed: bool
    approved: bool
    promoted: bool
    status: str
    reasons: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "cycle_name": self.cycle_name,
            "proposal": {
                "name": self.proposal.name,
                "hypothesis": self.proposal.hypothesis,
                "objective": self.proposal.objective,
                "expected_improvement": self.proposal.expected_improvement,
                "risk": self.proposal.risk,
                "scope": self.proposal.scope,
                "evidence": list(self.proposal.evidence),
                "seed_aware_candidate": self.proposal.candidate_factory is not None,
            },
            "assessment": asdict(self.assessment),
            "evaluation": self.evaluation.to_dict(),
            "evidence_gate_passed": self.evidence_gate_passed,
            "approved": self.approved,
            "promoted": self.promoted,
            "status": self.status,
            "reasons": list(self.reasons),
        }


class CycleJournal:
    """Single-writer append-only JSONL journal for completed cycle decisions."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def append(self, result: CycleResult) -> None:
        if not isinstance(result, CycleResult):
            raise TypeError("result must be a CycleResult")
        line = json.dumps(result.to_dict(), sort_keys=True, allow_nan=False)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(line + "\n")


def run_improvement_cycle(
    *,
    name: str,
    objective: str,
    cases: tuple[object, ...],
    baseline: Callable[[object], float],
    proposer: ImprovementProposer,
    seeds: tuple[int, ...],
    minimum_score: float = 0.0,
    minimum_improvement: float = 0.0,
    confidence_level: float = 0.95,
    bootstrap_samples: int = 10_000,
    bootstrap_seed: int = 0,
    weaknesses: tuple[str, ...] = (),
    approve: Callable[[ImprovementProposal, RepeatedExperimentReport], bool] | None = None,
    promote: Callable[[ImprovementProposal, RepeatedExperimentReport], None] | None = None,
    journal: CycleJournal | None = None,
) -> CycleResult:
    """Run one safe improvement cycle.

    Evidence passes only when every candidate trial meets the quality floor
    and the paired bootstrap lower confidence bound exceeds minimum_improvement.
    A passing candidate remains unpromoted unless approve returns True. The
    optional promote callback is the only integration hook and is never called
    before both gates pass. The caller owns sandboxing and rollback.
    """
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must be a non-empty string")
    if not isinstance(objective, str) or not objective.strip():
        raise ValueError("objective must be a non-empty string")
    if not callable(baseline) or not callable(proposer):
        raise TypeError("baseline and proposer must be callable")
    if isinstance(minimum_improvement, bool) or not isinstance(
        minimum_improvement, (int, float)
    ):
        raise TypeError("minimum_improvement must be numeric")
    if not 0.0 <= float(minimum_improvement) <= 1.0:
        raise ValueError("minimum_improvement must be between 0 and 1")
    normalized_cases = tuple(cases)
    if not normalized_cases:
        raise ValueError("at least one case is required")
    normalized_seeds = tuple(seeds)
    if not normalized_seeds:
        raise ValueError("at least one seed is required")

    baseline_scores = []
    for _seed in normalized_seeds:
        baseline_experiment = Experiment(
            name=name,
            cases=normalized_cases,
            baseline=baseline,
            candidate=baseline,
            minimum_score=minimum_score,
        )
        baseline_scores.append(run_experiment(baseline_experiment).baseline.mean)
    assessment = CapabilityAssessment(
        objective=objective,
        baseline_mean=statistics.fmean(baseline_scores),
        baseline_stdev=(
            statistics.stdev(baseline_scores) if len(baseline_scores) > 1 else 0.0
        ),
        trial_count=len(normalized_seeds),
        weaknesses=tuple(weaknesses),
    )
    proposal = proposer(assessment)
    if not isinstance(proposal, ImprovementProposal):
        raise TypeError("proposer must return an ImprovementProposal")

    evaluation = run_repeated_trials(
        lambda seed: Experiment(
            name=name,
            cases=normalized_cases,
            baseline=baseline,
            candidate=proposal.candidate,
            minimum_score=minimum_score,
            acceptance_threshold=0.0,
            notes=proposal.hypothesis,
        ),
        normalized_seeds,
        confidence_level=confidence_level,
        bootstrap_samples=bootstrap_samples,
        bootstrap_seed=bootstrap_seed,
    )
    comparison = evaluation.comparison
    candidate_quality_passed = all(trial.candidate.passed for trial in evaluation.trials)
    evidence_passed = (
        candidate_quality_passed
        and comparison.confidence_interval[0] > float(minimum_improvement)
    )
    reasons = []
    if not candidate_quality_passed:
        reasons.append("candidate failed the minimum quality floor in at least one trial")
    if comparison.confidence_interval[0] <= float(minimum_improvement):
        reasons.append("paired bootstrap lower confidence bound did not clear the improvement gate")

    approved = bool(approve(proposal, evaluation)) if evidence_passed and approve else False
    promoted = False
    if evidence_passed and approved and promote is not None:
        promote(proposal, evaluation)
        promoted = True
    if promoted:
        status = "promoted"
    elif not evidence_passed:
        status = "rejected"
    elif not approved:
        status = "awaiting_approval"
    else:
        status = "approved_not_promoted"
        reasons.append("no promotion callback was configured")

    result = CycleResult(
        cycle_name=name,
        proposal=proposal,
        assessment=assessment,
        evaluation=evaluation,
        evidence_gate_passed=evidence_passed,
        approved=approved,
        promoted=promoted,
        status=status,
        reasons=tuple(reasons),
    )
    if journal is not None:
        journal.append(result)
    return result
