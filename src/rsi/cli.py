"""Command-line entry point."""
from __future__ import annotations

import argparse
import json

from .benchmarks import exact_match
from .core import Experiment, run_experiment


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a reproducible RSI experiment.")
    parser.add_argument("--pretty", action="store_true", help="pretty-print the JSON report")
    args = parser.parse_args()

    cases = (
        ("4", "4"),
        ("9", "9"),
        ("15", "15"),
        ("21", "21"),
    )
    # Demonstration only: the candidate is intentionally imperfect so the
    # report illustrates how a regression is rejected.
    experiment = Experiment(
        name="exact-match-smoke-test",
        cases=cases,
        baseline=exact_match,
        candidate=lambda case: exact_match(case) if case[0] != "15" else 0.0,
        acceptance_threshold=0.01,
        minimum_score=0.75,
        notes="Replace the demonstration candidate with a researcher-supplied system.",
    )
    report = run_experiment(experiment)
    print(json.dumps(report.to_dict(), indent=2 if args.pretty else None))


if __name__ == "__main__":
    main()
