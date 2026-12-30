"""Small deterministic benchmarks for smoke-testing the RSI harness."""


def exact_match(case: tuple[str, str]) -> float:
    """Score a predicted string against its expected answer."""
    prediction, expected = case
    return float(prediction.strip().casefold() == expected.strip().casefold())


def arithmetic_cases() -> tuple[tuple[str, str], ...]:
    """Return tiny arithmetic examples as (prediction, expected) pairs."""
    return (
        ("4", "4"),
        ("9", "9"),
        ("15", "15"),
        ("21", "21"),
    )
