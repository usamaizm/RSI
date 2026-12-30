import json

import pytest

from rsi.records import ExperimentRecord, JsonlExperimentStore


def make_record(**overrides):
    values = dict(
        hypothesis="A revised prompt improves arithmetic accuracy.",
        objective="Increase exact-match score without regressions.",
        dataset_version="arithmetic-v1",
        baseline="prompt-baseline",
        candidate="prompt-candidate",
        model_config={"temperature": 0, "model": "local-test"},
        seed=7,
        report={"accepted": True, "improvement": 0.2},
        evidence=("Held-out arithmetic set",),
        disagreements=("Reviewer B questions task representativeness.",),
        dataset_digest="a" * 64,
        prompt_digest="b" * 64,
    )
    values.update(overrides)
    return ExperimentRecord(**values)


def test_record_round_trip():
    record = make_record()
    assert ExperimentRecord.from_dict(record.to_dict()) == record


def test_jsonl_store_appends_and_reads(tmp_path):
    store = JsonlExperimentStore(tmp_path / "history" / "experiments.jsonl")
    first, second = make_record(), make_record(hypothesis="A second hypothesis.")
    store.append(first)
    store.append(second)
    assert store.list_records() == [first, second]
    assert store.get(second.record_id) == second


def test_store_rejects_duplicate_record_ids(tmp_path):
    store = JsonlExperimentStore(tmp_path / "history.jsonl")
    record = make_record()
    store.append(record)
    with pytest.raises(ValueError, match="duplicate"):
        store.append(record)


def test_missing_store_is_empty(tmp_path):
    assert JsonlExperimentStore(tmp_path / "missing.jsonl").list_records() == []


def test_rejects_blank_required_metadata():
    with pytest.raises(ValueError, match="hypothesis"):
        make_record(hypothesis=" ")


def test_rejects_non_json_report():
    with pytest.raises((TypeError, ValueError)):
        make_record(report={"score": float("nan")})


def test_rejects_unknown_schema_version(tmp_path):
    path = tmp_path / "history.jsonl"
    path.write_text(json.dumps({"schema_version": 99}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 1"):
        JsonlExperimentStore(path).list_records()


def test_rejects_invalid_timestamp():
    with pytest.raises(ValueError, match="ISO-8601"):
        make_record(created_at="not-a-date")


def test_rejects_empty_evidence_entry():
    with pytest.raises(ValueError, match="evidence"):
        make_record(evidence=(" ",))


def test_record_preserves_optional_provenance_digests():
    record = make_record()
    restored = ExperimentRecord.from_dict(record.to_dict())
    assert restored.dataset_digest == "a" * 64
    assert restored.prompt_digest == "b" * 64


@pytest.mark.parametrize("field", ["dataset_digest", "prompt_digest"])
def test_rejects_invalid_provenance_digest(field):
    with pytest.raises(ValueError, match=field):
        make_record(**{field: "not-a-sha256-digest"})


def test_reads_legacy_schema_v1_record_without_provenance_digests():
    payload = make_record().to_dict()
    payload.pop("dataset_digest")
    payload.pop("prompt_digest")
    restored = ExperimentRecord.from_dict(payload)
    assert restored.dataset_digest is None
    assert restored.prompt_digest is None
