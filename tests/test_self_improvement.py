import json

import pytest

from rsi.self_improvement import (
    CycleJournal,
    ImprovementProposal,
    run_improvement_cycle,
)


def proposer(assessment):
    assert assessment.baseline_mean == pytest.approx(0.5)
    assert assessment.weaknesses == ("weak reasoning",)
    return ImprovementProposal(
        name="better-solver",
        hypothesis="A revised solver improves the held-out score.",
        objective="raise exact-match accuracy",
        candidate=lambda case: 0.8,
        expected_improvement=0.3,
        risk="low",
        evidence=("benchmark:arithmetic-v1",),
    )


def test_cycle_requires_evidence_and_explicit_approval_before_promotion(tmp_path):
    calls = []
    journal = CycleJournal(tmp_path / "cycles.jsonl")
    result = run_improvement_cycle(
        name="solver-cycle",
        objective="improve accuracy",
        cases=(1, 2, 3),
        baseline=lambda case: 0.5,
        proposer=proposer,
        seeds=(1, 2, 3, 4, 5),
        minimum_score=0.6,
        minimum_improvement=0.1,
        bootstrap_samples=500,
        approve=lambda proposal, report: True,
        promote=lambda proposal, report: calls.append(proposal.name),
        weaknesses=("weak reasoning",),
        journal=journal,
    )
    assert result.evidence_gate_passed
    assert result.approved
    assert result.promoted
    assert result.status == "promoted"
    assert calls == ["better-solver"]
    saved = json.loads((tmp_path / "cycles.jsonl").read_text())
    assert saved["status"] == "promoted"
    assert saved["evaluation"]["seeds"] == [1, 2, 3, 4, 5]


def test_cycle_does_not_promote_without_approval():
    calls = []
    result = run_improvement_cycle(
        name="approval-cycle",
        objective="improve accuracy",
        cases=(1, 2),
        baseline=lambda case: 0.5,
        proposer=proposer,
        seeds=(1, 2, 3, 4, 5),
        minimum_score=0.6,
        minimum_improvement=0.1,
        bootstrap_samples=500,
        promote=lambda proposal, report: calls.append(True),
    )
    assert result.evidence_gate_passed
    assert result.status == "awaiting_approval"
    assert not result.promoted
    assert calls == []


def test_cycle_rejects_candidate_that_does_not_clear_statistical_gate():
    calls = []
    result = run_improvement_cycle(
        name="weak-cycle",
        objective="improve accuracy",
        cases=(1, 2),
        baseline=lambda case: 0.5,
        proposer=lambda assessment: ImprovementProposal(
            name="tiny-change",
            hypothesis="Tiny change",
            objective="improve",
            candidate=lambda case: 0.51,
        ),
        seeds=(1, 2, 3, 4, 5),
        minimum_improvement=0.05,
        bootstrap_samples=500,
        approve=lambda proposal, report: True,
        promote=lambda proposal, report: calls.append(True),
    )
    assert not result.evidence_gate_passed
    assert result.status == "rejected"
    assert calls == []


def test_promotion_callback_exception_is_not_hidden():
    with pytest.raises(RuntimeError, match="deployment failed"):
        run_improvement_cycle(
            name="failed-promotion",
            objective="improve accuracy",
            cases=(1, 2),
            baseline=lambda case: 0.5,
            proposer=proposer,
            seeds=(1, 2, 3, 4, 5),
            minimum_score=0.6,
            minimum_improvement=0.1,
            bootstrap_samples=500,
            approve=lambda proposal, report: True,
            promote=lambda proposal, report: (_ for _ in ()).throw(
                RuntimeError("deployment failed")
            ),
        )
