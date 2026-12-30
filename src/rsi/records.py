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

    Values in model_config and report must be JSON-serializable. Evidence and
    disagreements are plain-text notes or stable references, not assertions
    that the framework has independently verified.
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
    record_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def __post_init__(self) -> None:
        for name in ("hypothesis", "objective", "dataset_version", "baseline", "candidate"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} must not be empty")
        if not self.record_id.strip():
            raise ValueError("record_id must not be empty")
        if self.seed is not None and (isinstance(self.seed, bool) or not isinstance(self.seed, int)):
            raise ValueError("seed must be an integer or None")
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
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "ExperimentRecord":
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
            record_id=value["record_id"],
            created_at=value["created_at"],
        )


class JsonlExperimentStore:
    """Append-only JSON Lines store; each line is one complete record."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def append(self, record: ExperimentRecord) -> None:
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
