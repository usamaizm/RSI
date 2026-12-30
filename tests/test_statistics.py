import pytest

from rsi.statistics import compare_paired_trials


def test_paired_trials_detect_consistent_improvement():
    result = compare_paired_trials(
        [0.50, 0.55, 0.52, 0.51],
        [0.70, 0.72, 0.71, 0.69],
        bootstrap_samples=1000,
        seed=7,
    )
    assert result.trials == 4
    assert result.mean_difference == pytest.approx(0.185)
    assert result.improvements == 4
    assert result.regressions == 0
    assert result.confidence_interval[0] > 0
    assert result.interval_excludes_zero


def test_bootstrap_is_reproducible_for_seed():
    args = ([0.4, 0.6, 0.5], [0.5, 0.55, 0.7])
    assert compare_paired_trials(*args, bootstrap_samples=500, seed=42) == compare_paired_trials(
        *args, bootstrap_samples=500, seed=42
    )


def test_regressions_and_ties_are_reported():
    result = compare_paired_trials([0.5, 0.5, 0.5], [0.6, 0.4, 0.5], bootstrap_samples=500)
    assert (result.improvements, result.regressions, result.ties) == (1, 1, 1)


def test_mismatched_trial_counts_are_rejected():
    with pytest.raises(ValueError, match="same number"):
        compare_paired_trials([0.5], [0.5, 0.6])


@pytest.mark.parametrize("scores", [[], [float("nan")], [1.1], [True], ["0.5"]])
def test_invalid_scores_are_rejected(scores):
    with pytest.raises((ValueError, TypeError)):
        compare_paired_trials(scores, [0.5] * len(scores))


@pytest.mark.parametrize("level", [0, 1, float("nan")])
def test_invalid_confidence_level_is_rejected(level):
    with pytest.raises(ValueError):
        compare_paired_trials([0.5], [0.6], confidence_level=level)


def test_bootstrap_sample_count_is_validated():
    with pytest.raises(ValueError, match="at least 100"):
        compare_paired_trials([0.5], [0.6], bootstrap_samples=99)
