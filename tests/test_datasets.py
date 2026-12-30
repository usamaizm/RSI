import pytest

from rsi.datasets import DatasetRegistry, DatasetVersion


def sample(**kwargs):
    values = dict(
        name="reasoning",
        version="v1",
        splits={
            "train": [{"input": "1+1", "target": "2"}],
            "test": [{"input": "2+2", "target": "4"}],
        },
        metadata={"source": "synthetic", "license": "CC0-1.0"},
    )
    values.update(kwargs)
    return DatasetVersion(**values)


def test_dataset_digest_is_stable_and_content_addressed():
    first = sample()
    same = sample()
    changed = sample(splits={"train": [{"input": "1+1", "target": "3"}]})
    assert first.digest == same.digest
    assert first.digest != changed.digest
    assert len(first.digest) == 64


def test_cases_are_detached_from_constructor_and_accessor():
    source = [{"input": "1+1", "target": "2"}]
    dataset = sample(splits={"train": source})
    source[0]["target"] = "9"
    cases = dataset.cases("train")
    cases[0]["target"] = "8"
    assert dataset.cases("train")[0]["target"] == "2"


def test_named_splits_and_unknown_split():
    dataset = sample()
    assert dataset.split_names == ("train", "test")
    assert dataset.cases("test")[0]["target"] == "4"
    with pytest.raises(KeyError, match="unknown dataset split"):
        dataset.cases("validation")


@pytest.mark.parametrize("splits", [{}, {"train": []}, {" ": [{"x": 1}]}, {"train": [object()]}])
def test_invalid_splits_are_rejected(splits):
    with pytest.raises((ValueError, TypeError)):
        sample(splits=splits)


def test_non_json_values_are_rejected():
    with pytest.raises(ValueError, match="JSON-compatible"):
        sample(metadata={"not_finite": float("nan")})


def test_registry_is_explicit_and_does_not_overwrite():
    registry = DatasetRegistry()
    dataset = sample()
    registry.register(dataset)
    assert registry.get("reasoning", "v1") is dataset
    assert registry.list_versions("reasoning") == (dataset,)
    with pytest.raises(ValueError, match="already registered"):
        registry.register(sample())


def test_dataset_attributes_are_immutable():
    dataset = sample()
    with pytest.raises(AttributeError, match="immutable"):
        dataset.version = "v2"


def test_dataset_attributes_cannot_be_deleted_or_replaced():
    dataset = sample()
    with pytest.raises(AttributeError, match="immutable"):
        del dataset.version
    with pytest.raises(AttributeError, match="immutable"):
        del dataset.digest
    assert dataset.version == "v1"
    assert len(dataset.digest) == 64
