# Contributing

Thanks for helping improve RSI. The project is an experimental research
framework; contributions should favor reproducibility, inspectability, and
clear limits over claims of autonomous capability.

## Development setup

Use Python 3.10 or newer:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
rsi --pretty
```

## Contribution expectations

- Add or update tests for behavior changes and bug fixes.
- Keep the core free of mandatory hosted-provider SDKs and network access.
- Make provider selection and resource use explicit.
- Preserve dataset, model, prompt, and configuration provenance where relevant.
- Do not commit credentials, private datasets, or personally identifying data.
- Avoid describing benchmark gains as general intelligence gains.
- Document breaking API changes and compatibility implications.

## Pull requests

Describe the motivation, behavioral change, test evidence, and known
limitations. For evaluation changes, explain the metric, benchmark scope,
and any risk of contamination or overfitting.
