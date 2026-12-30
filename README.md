# RSI — Recursive Self-Improvement Research Platform

RSI is an experimental framework for designing, running, and comparing AI
self-improvement research. The first milestone is a reproducible evaluation
harness that compares a researcher-supplied candidate against a baseline on
identical benchmark cases.

## Research loop

1. Define an objective and benchmark cases.
2. Supply a baseline and a candidate implementation.
3. Evaluate both on the same cases.
4. Compare mean scores against a quality floor and improvement threshold.
5. Keep or reject the candidate based on measured results.
6. Record the experiment and repeat with a new, explicit hypothesis.

**RSI does not autonomously rewrite or deploy itself.** Candidate changes are
provided by the researcher. This keeps experiments inspectable and makes
regressions visible before any proposed change is adopted.

## Quick start

Requires Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
rsi --pretty
pytest
```

On Windows, activate the environment with `.venv\\Scripts\\activate`.

## Python API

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

Scores must be finite numbers between 0 and 1. Acceptance requires the
candidate to meet `minimum_score` and improve over the baseline by at least
`acceptance_threshold`. Both implementations receive the same cases.

## Provider architecture

The core defines a small `ModelProvider` protocol. Providers accept a
`GenerationRequest` and return a `GenerationResponse` that records provider
and model identifiers. `ProviderRegistry` makes selection explicit and
rejects accidental name collisions. The built-in `CallableProvider` adapts
a researcher-owned local inference callable without importing a model runtime.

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

Hosted integrations (for example OpenAI, Anthropic, or Google) should be
optional packages implementing the same protocol. They must not be imported
by the core or selected implicitly. Local model runtimes can be integrated
the same way. Provider adapters are responsible for recording model/version
and relevant inference settings; secrets must never enter experiment reports.

The provider interface is intentionally narrow: it standardizes text
generation, not tool use, training, agent autonomy, or claims of intelligence.
Those capabilities require separate contracts and evaluations.

## Experiment history

Completed runs can be stored locally as append-only JSON Lines records.
Each record captures the hypothesis, objective, dataset version, baseline
and candidate identifiers, model configuration, seed, measured report,
evidence references, and disagreements.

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
    evidence=("evaluation-run-2026-01",),
    disagreements=("Reviewer B questions task representativeness.",),
)
store.append(record)
history = store.list_records()
```

Records are versioned, JSON-serializable, and preserve disagreement rather
than forcing premature consensus. Evidence strings are references supplied
by the researcher; RSI does not independently verify them. The JSONL store
is intentionally simple and local, not a multi-writer database or tamper-proof
audit log. Keep the file under version control or use an external archival
system when stronger provenance is required. Do not store credentials or
private data in records.

## Current scope

- Deterministic baseline-versus-candidate evaluation
- Quality floors and improvement thresholds
- JSON-serializable experiment reports
- Provider-neutral generation request/response contracts
- Explicit provider registry and local callable adapter
- Local append-only experiment history with evidence/disagreement fields
- Unit tests for evaluation, provider contracts, and record persistence

## Planned research milestones

- [ ] Benchmark registry and dataset versioning
- [ ] Repeated trials, confidence intervals, and significance analysis
- [ ] Model/agent adapters with explicit resource limits
- [ ] Hypothesis and proposal tracking
- [ ] Human-reviewed promotion workflow
- [ ] Dashboard for comparing experiment runs

## Research integrity

Use held-out test sets to reduce benchmark overfitting. Track model versions,
prompts, configuration, dataset versions, and random seeds. A score increase
on one benchmark is not evidence of general intelligence improvement.
Review proposed changes before integrating them into any production system.

## License

Apache-2.0. See [LICENSE](LICENSE).
