"""Local, append-only experiment records for reproducible research."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Mapping
from uuid import uuid4


@dataclass(frozen=True)
class ExperimentRecord:
    """Research context and results for one completed experiment run.

    Evidence and disagreements are researcher-supplied notes or references;
    this class does not independently verify their contents.
    """

    hypothesis: str
    objective: str
    dataset_version: str
    baseline: str
    candidate: str
    report: Mapping[str, Any]
    model_config: Mapping[str, Any] = field(default_factory=dict)
    seed: int | None = None
    evidence: tuple[str, ...] = ()
    disagreements: tuple[str, ...] = ()
    dataset_digest: str | None = None
    prompt_digest: str | None = None
    record_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def __post_init__(self) -> None:
        for name in ("hypothesis", "objective", "dataset_version", "baseline", "candidate", "record_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.created_at, str):
            raise TypeError("created_at must be an ISO-8601 string")
        try:
            datetime.fromisoformat(self.created_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("created_at must be a valid ISO-8601 timestamp") from exc
        if not isinstance(self.report, Mapping):
            raise TypeError("report must be a mapping")
        if not isinstance(self.model_config, Mapping):
            raise TypeError("model_config must be a mapping")
        if self.seed is not None and (
            isinstance(self.seed, bool) or not isinstance(self.seed, int)
        ):
            raise ValueError("seed must be an integer or None")
        for field_name in ("dataset_digest", "prompt_digest"):
            digest = getattr(self, field_name)
            if digest is not None and (
                not isinstance(digest, str)
                or len(digest) != 64
                or any(char not in "0123456789abcdef" for char in digest.lower())
            ):
                raise ValueError(f"{field_name} must be a 64-character SHA-256 hex digest or None")
        for field_name in ("evidence", "disagreements"):
            values = tuple(getattr(self, field_name))
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{field_name} must contain non-empty strings")
            object.__setattr__(self, field_name, values)
        # Fail early instead of allowing an unusable record into the store.
        json.dumps(self.to_dict(), allow_nan=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "record_id": self.record_id,
            "created_at": self.created_at,
            "hypothesis": self.hypothesis,
            "objective": self.objective,
            "dataset_version": self.dataset_version,
            "baseline": self.baseline,
            "candidate": self.candidate,
            "model_config": dict(self.model_config),
            "seed": self.seed,
            "report": dict(self.report),
            "evidence": list(self.evidence),
            "disagreements": list(self.disagreements),
            "dataset_digest": self.dataset_digest,
            "prompt_digest": self.prompt_digest,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "ExperimentRecord":
        if not isinstance(value, Mapping):
            raise TypeError("experiment record must be a mapping")
        if value.get("schema_version") != 1:
            raise ValueError("unsupported experiment record schema_version")
        return cls(
            hypothesis=value["hypothesis"],
            objective=value["objective"],
            dataset_version=value["dataset_version"],
            baseline=value["baseline"],
            candidate=value["candidate"],
            report=value["report"],
            model_config=value.get("model_config", {}),
            seed=value.get("seed"),
            evidence=tuple(value.get("evidence", ())),
            disagreements=tuple(value.get("disagreements", ())),
            dataset_digest=value.get("dataset_digest"),
            prompt_digest=value.get("prompt_digest"),
            record_id=value["record_id"],
            created_at=value["created_at"],
        )


class JsonlExperimentStore:
    """Append-only JSON Lines store intended for one local writer."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def append(self, record: ExperimentRecord) -> None:
        if not isinstance(record, ExperimentRecord):
            raise TypeError("record must be an ExperimentRecord")
        if self.get(record.record_id) is not None:
            raise ValueError(f"duplicate experiment record_id: {record.record_id}")
        line = json.dumps(record.to_dict(), sort_keys=True, allow_nan=False)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(line + "\n")

    def list_records(self) -> list[ExperimentRecord]:
        if not self.path.exists():
            return []
        records = []
        with self.path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    records.append(ExperimentRecord.from_dict(json.loads(line)))
                except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
                    raise ValueError(
                        f"invalid experiment record at line {line_number}: {exc}"
                    ) from exc
        return records

    def get(self, record_id: str) -> ExperimentRecord | None:
        for record in self.list_records():
            if record.record_id == record_id:
                return record
        return None
