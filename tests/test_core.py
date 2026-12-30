import pytest
from rsi.core import Experiment, run_experiment

def test_candidate_improvement_is_accepted():
    experiment=Experiment("improves",(1,2,3),lambda _:0.5,lambda _:0.8,0.1,0.7)
    report=run_experiment(experiment)
    assert report.accepted is True
    assert report.improvement==pytest.approx(0.3)

def test_regression_is_rejected():
    experiment=Experiment("regression",(1,2),lambda _:0.8,lambda _:0.7)
    assert run_experiment(experiment).accepted is False

def test_empty_cases_are_rejected():
    with pytest.raises(ValueError,match="at least one"):
        Experiment("empty",(),lambda _:1,lambda _:1)

def test_invalid_scores_are_rejected():
    experiment=Experiment("invalid",(1,),lambda _:0.5,lambda _:1.5)
    with pytest.raises(ValueError,match="between 0 and 1"):
        run_experiment(experiment)
