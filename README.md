# RSI — Recursive Self-Improvement Engine

RSI is an experimental Python framework for bounded recursive self-improvement
cycles: assess a baseline, propose a change, evaluate it against the unchanged
baseline, apply evidence and approval gates, and expose a controlled promotion
hook. Proposers and promotion backends are pluggable.

The first implementation is provider-neutral and deterministic. It does not
claim to rewrite its own source or deploy changes autonomously: candidate
generation, sandboxing, approval, deployment, and rollback remain explicit
integration boundaries.

## Status

- Python 3.10–3.13; Apache-2.0; no mandatory runtime dependencies
- Repeated paired evaluation with seeded bootstrap evidence
- Pluggable proposal and promotion interfaces
- Explicit approval before promotion; append-only cycle journal
- CI tests, CLI smoke checks, and package builds on supported Python versions

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
rsi --pretty
```

On Windows, activate with `.venv\\Scripts\\activate`.

## Run a recursive improvement cycle

A cycle calls a proposer with a baseline capability assessment. The proposer
returns a falsifiable hypothesis and candidate implementation. RSI evaluates
baseline and candidate on the same cases across explicit seeds, then requires
both a quality floor and a paired-bootstrap lower confidence bound above the
configured improvement threshold. Evidence alone cannot promote a candidate:
an approval callback must explicitly return true.

```python
from rsi import CycleJournal, ImprovementProposal, run_improvement_cycle


def propose(assessment):
    # Replace this deterministic example with a research/LLM-backed proposer.
    return ImprovementProposal(
        name="improved-solver",
        hypothesis="The revised solver improves held-out accuracy.",
        objective=assessment.objective,
        candidate=lambda case: 0.9,
        expected_improvement=0.2,
        risk="low",
        scope="isolated-candidate",
        evidence=("benchmark:held-out-v1",),
    )


result = run_improvement_cycle(
    name="solver-cycle-001",
    objective="improve held-out task accuracy",
    cases=("case-a", "case-b", "case-c"),
    baseline=lambda case: 0.6,
    proposer=propose,
    seeds=(11, 22, 33, 44, 55),
    minimum_score=0.7,
    minimum_improvement=0.05,
    bootstrap_samples=10_000,
    approve=lambda proposal, report: human_review_passed(proposal, report),
    promote=lambda proposal, report: promote_in_isolated_runtime(proposal, report),
    journal=CycleJournal("research/cycles.jsonl"),
)
print(result.to_dict())
```

The proposer sees the measured baseline mean, baseline variation, trial count,
objective, and caller-supplied weaknesses. For stochastic implementations,
supply `baseline_factory(seed)` and `candidate_factory(seed)` on the proposal
so each paired trial uses the same seed on both sides. If omitted, the cycle
uses the fixed callables and repeats a deterministic comparison. A proposal
records its hypothesis, expected improvement, risk, scope, and evidence
references. The cycle result records paired trials, bootstrap comparison,
gate decision, approval, promotion outcome, and reasons.

Promotion is only a callback. The caller must implement an isolated execution
environment, resource limits, artifact provenance, rollback, and policy
checks appropriate to its system. RSI never mutates the running Python process
or repository as a side effect. If evidence fails, promotion is not called.
If evidence passes but approval is absent or false, the result remains
`awaiting_approval`. If approved but no promotion callback is configured,
the result is `approved_not_promoted`.

## The recursive loop

1. **Assess** current capability against a versioned benchmark.
2. **Discover** weaknesses and opportunities from evaluation results.
3. **Propose** a falsifiable improvement with scope, risk, and expected impact.
4. **Implement** a candidate behind a pluggable proposer/executor boundary.
5. **Evaluate** baseline and candidate on paired cases and repeated seeds.
6. **Gate** on quality, statistical evidence, safety checks, and explicit approval.
7. **Promote or reject**, retaining an auditable record and rollback boundary.
8. **Repeat** from the newly promoted system's measured capabilities.

The current cycle API implements assessment, proposal handoff, repeated
evaluation, evidence gating, approval, promotion handoff, and journaling.
Automated code-writing agents, isolated sandboxes, policy evaluators,
artifact registries, and rollback-capable deployment adapters are future
integrations, not capabilities claimed by this release.

## Lower-level evaluation

```python
from rsi.core import Experiment, run_experiment

experiment = Experiment(
    name="example-improvement",
    cases=(1, 2, 3, 4),
    baseline=lambda value: 0.6,
    candidate=lambda value: 0.8,
    acceptance_threshold=0.05,
    minimum_score=0.7,
)
report = run_experiment(experiment)
print(report.to_dict())
```

Each implementation receives the same ordered cases. Scores must be finite
numeric values in [0, 1]. This single-run comparison is not a statistical test.

## Datasets and reproducibility

`DatasetVersion` provides immutable, content-addressed snapshots with named
splits. Record dataset digests, prompt digests, provider/model configuration,
and seeds alongside results. Keep train/validation/test separation and avoid
benchmark leakage. The registry is in-memory and does not download, persist,
or license datasets.

`run_repeated_trials` executes paired baseline/candidate comparisons under
unique explicit seeds. The factory must apply each seed to all stochastic
components being controlled; RSI does not seed provider runtimes or global
random generators automatically.

`compare_paired_trials` reports paired differences, a seeded percentile
bootstrap interval, bootstrap fraction of positive resampled means, and
counts of improvements, regressions, and ties. The interval is descriptive
evidence, not a guarantee of significance or generalization. With few trials,
it can be unstable.

## Providers and experiment history

The `ModelProvider` protocol and explicit `ProviderRegistry` provide a
provider-neutral model interface. `CallableProvider` wraps a researcher-owned
callable; hosted integrations should be optional packages.

`JsonlExperimentStore` stores experiment records as append-only JSON Lines.
`CycleJournal` stores cycle decisions similarly. Both are single-writer local
stores, not encrypted, tamper-proof, or transactional databases. Do not put
secrets or sensitive personal data in research records.

## Safety and research integrity

A higher score on one benchmark is not evidence of general intelligence
improvement. Use held-out data, repeated trials, independent review, and
regression checks. Never let a candidate alter the evaluator or benchmark
used to approve itself. Run untrusted candidate code in a separately
configured sandbox with resource and network restrictions; the core library
does not provide that sandbox. Proposal evidence is supplied by the proposer
and is not independently verified.

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## License

Apache-2.0. See [LICENSE](LICENSE).
