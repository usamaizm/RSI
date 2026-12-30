import pytest

from rsi.core import Experiment, run_experiment


def test_candidate_improvement_is_accepted():
    experiment = Experiment("improves", (1, 2, 3), lambda _: 0.5, lambda _: 0.8, 0.1, 0.7)
    report = run_experiment(experiment)
    assert report.accepted is True
    assert report.improvement == pytest.approx(0.3)


def test_regression_is_rejected():
    experiment = Experiment("regression", (1, 2), lambda _: 0.8, lambda _: 0.7)
    assert run_experiment(experiment).accepted is False


def test_empty_cases_are_rejected():
    with pytest.raises(ValueError, match="at least one"):
        Experiment("empty", (), lambda _: 1, lambda _: 1)


@pytest.mark.parametrize("threshold", [-0.1, 1.1, float("nan"), float("inf")])
def test_invalid_acceptance_threshold_is_rejected(threshold):
    with pytest.raises(ValueError):
        Experiment("invalid", (1,), lambda _: 0.5, lambda _: 0.5, threshold)


@pytest.mark.parametrize("minimum", [-0.1, 1.1, float("nan")])
def test_invalid_minimum_score_is_rejected(minimum):
    with pytest.raises(ValueError):
        Experiment("invalid", (1,), lambda _: 0.5, lambda _: 0.5, minimum_score=minimum)


def test_non_callable_implementations_are_rejected():
    with pytest.raises(TypeError, match="callable"):
        Experiment("invalid", (1,), None, lambda _: 0.5)  # type: ignore[arg-type]


@pytest.mark.parametrize("score", [float("nan"), float("inf"), -0.1, 1.1])
def test_invalid_scores_are_rejected(score):
    experiment = Experiment("invalid", (1,), lambda _: 0.5, lambda _: score)
    with pytest.raises(ValueError):
        run_experiment(experiment)


@pytest.mark.parametrize("score", [True, "0.5", None])
def test_non_numeric_scores_are_rejected(score):
    experiment = Experiment("invalid", (1,), lambda _: 0.5, lambda _: score)
    with pytest.raises(TypeError, match="non-numeric"):
        run_experiment(experiment)


def test_cases_are_snapshotted_as_tuple():
    cases = [1, 2]
    experiment = Experiment("snapshot", cases, lambda _: 0.5, lambda _: 0.5)
    cases.append(3)
    assert experiment.cases == (1, 2)


def test_empty_name_is_rejected():
    with pytest.raises(ValueError, match="name"):
        Experiment(" ", (1,), lambda _: 0.5, lambda _: 0.5)


def test_repeated_trials_preserve_seed_order_and_compare_paired_means():
    from rsi.core import run_repeated_trials

    result = run_repeated_trials(
        lambda seed: Experiment(
            "seeded-demo",
            (1, 2),
            lambda _: 0.5 + seed / 100,
            lambda _: 0.6 + seed / 100,
        ),
        [3, 1, 2],
        bootstrap_samples=200,
        bootstrap_seed=9,
    )
    assert result.seeds == (3, 1, 2)
    assert len(result.trials) == 3
    assert result.comparison.mean_difference == pytest.approx(0.1)
    assert result.comparison.improvements == 3


def test_repeated_trials_reject_duplicate_or_invalid_seeds():
    from rsi.core import run_repeated_trials

    factory = lambda seed: Experiment("seeded", (1,), lambda _: 0.5, lambda _: 0.6)
    with pytest.raises(ValueError, match="unique"):
        run_repeated_trials(factory, [1, 1])
    with pytest.raises(TypeError, match="integers"):
        run_repeated_trials(factory, [True])


def test_repeated_trials_require_consistent_experiment_name():
    from rsi.core import run_repeated_trials

    with pytest.raises(ValueError, match="same experiment name"):
        run_repeated_trials(
            lambda seed: Experiment(str(seed), (1,), lambda _: 0.5, lambda _: 0.6),
            [1, 2],
        )
