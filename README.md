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

## Current scope

- Deterministic baseline-versus-candidate evaluation
- Quality floors and improvement thresholds
- JSON-serializable experiment reports
- Provider-neutral generation request/response contracts
- Explicit provider registry (no hidden default provider)
- Local callable adapter with no vendor SDK or network dependency
- Unit tests for evaluation and provider contracts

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

## Planned research milestones

- [ ] Benchmark registry and dataset versioning
- [ ] Repeated trials, confidence intervals, and significance analysis
- [ ] Model/agent adapters with explicit resource limits
- [ ] Experiment history and reproducibility metadata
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
