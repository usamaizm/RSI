"""Command-line entry point."""
import argparse
import json

from .benchmarks import exact_match
from .core import Experiment, run_experiment


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run a reproducible RSI experiment."
    )
    parser.add_argument(
        "--pretty", action="store_true", help="pretty-print the JSON report"
    )
    args = parser.parse_args()

    cases = (("4", "4"), ("9", "9"), ("15", "15"), ("21", "21"))
    experiment = Experiment(
        name="exact-match-smoke-test",
        cases=cases,
        baseline=lambda case: 0.75 * exact_match(case),
        candidate=exact_match,
        acceptance_threshold=0.01,
        minimum_score=0.75,
        notes="Demonstration only; replace with a researcher-supplied system.",
    )
    report = run_experiment(experiment)
    print(json.dumps(report.to_dict(), indent=2 if args.pretty else None))


if __name__ == "__main__":
    main()
