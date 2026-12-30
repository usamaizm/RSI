"""Small deterministic benchmarks for smoke-testing the RSI harness."""
def exact_match(case: tuple[str,str]) -> float:
    prediction, expected=case
    return float(prediction.strip().casefold()==expected.strip().casefold())

def arithmetic_cases() -> tuple[tuple[str,str],...]:
    return (("4","4"),("9","9"),("15","15"),("21","21"))
