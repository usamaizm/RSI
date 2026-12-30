# RSI — Recursive Self-Improvement Research Platform

RSI is an experimental Python framework for designing, running, and comparing
AI improvement experiments. Its current foundation is a reproducible
baseline-versus-candidate evaluation harness with explicit provider contracts
and local experiment history.

> RSI is research infrastructure, not an autonomous self-modifying system.
> Candidate changes are supplied and reviewed by researchers.

## Status

- Python 3.10–3.13
- Apache-2.0
- No mandatory runtime dependencies
- Local-first; hosted model integrations are optional
- CI runs tests, CLI smoke checks, and package builds on supported Python versions

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
rsi --pretty
```

On Windows, activate with `.venv\\Scripts\\activate`.

## Evaluation

```python
from rsi.core import Experiment, run_experiment

cases = (1, 2, 3, 4)
experiment = Experiment(
    name="example-improvement",
    cases=cases,
    baseline=lambda value: 0.6,
    candidate=lambda value: 0.8,
    acceptance_threshold=0.05,
    minimum_score=0.7,
    notes="Describe the hypothesis being tested.",
)
report = run_experiment(experiment)
print(report.to_dict())
assert report.accepted
```

Each implementation receives the same ordered cases. Scores must be finite
numeric values in [0, 1]. Acceptance requires the candidate to meet the
quality floor and improve over the baseline by at least the configured
threshold. This is a simple gate, not a statistical significance test.

## Dataset versions

Experiments should identify the exact dataset version they evaluate. RSI provides
an immutable, content-addressed dataset snapshot with named splits:

```python
from rsi.datasets import DatasetRegistry, DatasetVersion

dataset = DatasetVersion(
    name="arithmetic",
    version="v1",
    splits={
        "train": [{"input": "1 + 1", "target": "2"}],
        "test": [{"input": "2 + 2", "target": "4"}],
    },
    metadata={"source": "synthetic", "license": "CC0-1.0"},
)
registry = DatasetRegistry()
registry.register(dataset)
test_cases = dataset.cases("test")
print(dataset.digest)  # SHA-256 over canonical dataset content and metadata
```

The digest changes when the dataset name, version, metadata, split names, or
case contents change. Case access returns detached snapshots. The registry is
currently in-memory and explicit; it does not download, persist, or license
datasets on a researcher's behalf. Keep train/validation/test separation and
record the dataset digest alongside experiment results.

## Repeated-trial statistics

For stochastic systems, run baseline and candidate under paired, comparable
conditions (for example, matching seeds and dataset slices), then summarize
the trial-level scores:

```python
from rsi.statistics import compare_paired_trials

comparison = compare_paired_trials(
    baseline_scores=[0.61, 0.60, 0.63, 0.62, 0.59],
    candidate_scores=[0.65, 0.64, 0.66, 0.65, 0.63],
    confidence_level=0.95,
    bootstrap_samples=10_000,
    seed=42,
)
print(comparison.to_dict())
```

This reports paired mean/median difference, variation, a seeded percentile
bootstrap interval, bootstrap fraction of positive resampled means, and counts
of improvements, regressions, and ties. The interval is descriptive evidence,
not a guarantee of statistical significance or generalization. Pairing is
important: each baseline trial must correspond to the candidate trial under
the same conditions. The bootstrap resamples trial-level paired differences;
with few trials, the interval can be unstable. RSI does not yet automate
stochastic trial execution or correct for multiple comparisons.

## Repeated experiment execution

Use `run_repeated_trials` to execute baseline/candidate comparisons under an
explicit list of unique seeds. The factory receives each seed and must apply it
to the stochastic components being controlled:

```python
from rsi import Experiment, run_repeated_trials


def build_trial(seed):
    # Pass seed to your own model/provider and data-ordering configuration.
    return Experiment(
        name="prompt-ablation",
        cases=("case-a", "case-b", "case-c"),
        baseline=lambda case: baseline_system(case, seed=seed),
        candidate=lambda case: candidate_system(case, seed=seed),
        acceptance_threshold=0.01,
    )

repeated = run_repeated_trials(
    build_trial,
    seeds=[11, 22, 33, 44, 55],
    bootstrap_samples=10_000,
    bootstrap_seed=7,
)
print(repeated.to_dict())
```

The runner preserves seed order, rejects duplicate seeds and inconsistent
experiment names, and summarizes each trial's paired baseline/candidate means.
It does not seed global random generators or provider runtimes automatically;
the factory is responsible for applying the supplied seed consistently.
The bootstrap seed controls only the statistical resampling step.

## Model providers

The core defines a small `ModelProvider` protocol. Providers accept a
`GenerationRequest` and return a `GenerationResponse` with provider/model
attribution. The registry requires explicit registration and selection.

```python
from rsi.providers import CallableProvider, GenerationRequest, ProviderRegistry

provider = CallableProvider(
    lambda request: my_local_model(request.prompt),
    name="local",
    model="my-model-v1",
)
providers = ProviderRegistry()
providers.register(provider)
response = providers.get("local").generate(
    GenerationRequest("Propose a testable improvement hypothesis.")
)
print(response.text, response.provider, response.model)
```

The local adapter wraps a researcher-owned callable; it does not load a model
runtime or manage resource limits. Hosted integrations should be optional
packages and must not be imported or selected implicitly by the core.

## Experiment history

Completed runs can be stored as append-only JSON Lines records:

```python
from rsi.records import ExperimentRecord, JsonlExperimentStore

store = JsonlExperimentStore("research/experiments.jsonl")
record = ExperimentRecord(
    hypothesis="The revised prompt improves arithmetic accuracy.",
    objective="Improve held-out exact-match score.",
    dataset_version="arithmetic-v1",
    baseline="prompt-baseline",
    candidate="prompt-candidate",
    model_config={"provider": "local", "model": "my-model-v1", "temperature": 0},
    seed=42,
    report=report.to_dict(),
    evidence=("evaluation-run-001",),
    disagreements=("Reviewer B questions task representativeness.",),
)
store.append(record)
history = store.list_records()
```

Records preserve hypotheses, objective, dataset version and optional SHA-256
dataset digest, implementation identifiers, configuration, seed, report,
optional prompt digest, evidence references, and disagreements. Digests let a
researcher verify which exact dataset and prompt were evaluated without
requiring raw prompt text to be stored in the record. Evidence is researcher-supplied and not independently verified.
The store is for a single local writer; it is not a database, encrypted store,
or tamper-proof audit log. Do not put secrets or sensitive personal data in
research records.

## Project layout

- `src/rsi/core.py`: evaluation contracts and acceptance logic
- `src/rsi/providers/`: provider protocol, local adapter, registry
- `src/rsi/records.py`: versioned experiment records and JSONL store
- `src/rsi/benchmarks.py`: small deterministic smoke benchmark
- `tests/`: unit tests
- `.github/workflows/ci.yml`: supported-Python test/build matrix

## Research integrity and limitations

A higher score on one benchmark is not evidence of general intelligence
improvement. Use held-out data, record model and prompt versions, track
random seeds, repeat stochastic trials, and inspect regressions. The current
harness does not calculate confidence intervals, prevent benchmark leakage,
or verify evidence provenance. Review all proposed changes before integrating
them into production systems.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidance and
[SECURITY.md](SECURITY.md) for the project's current security boundaries.

## License

Apache-2.0. See [LICENSE](LICENSE).
