"""Immutable, content-addressed dataset versions for research experiments."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import hashlib
import json
from typing import Any


def _canonical_json(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("dataset content must be finite JSON-compatible data") from exc


class DatasetVersion:
    """A named, immutable snapshot of JSON-compatible cases grouped into splits.

    The SHA-256 digest covers the name, version, metadata, and all split contents.
    Accessors return fresh objects so callers cannot mutate the stored snapshot.
    """

    __slots__ = ("name", "version", "_metadata_json", "_split_json", "digest")

    def __setattr__(self, name: str, value: Any) -> None:
        if hasattr(self, name):
            raise AttributeError("DatasetVersion is immutable")
        object.__setattr__(self, name, value)

    def __delattr__(self, name: str) -> None:
        raise AttributeError("DatasetVersion is immutable")

    def __init__(
        self,
        name: str,
        version: str,
        splits: Mapping[str, Sequence[Mapping[str, Any]]],
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("dataset name must be a non-empty string")
        if not isinstance(version, str) or not version.strip():
            raise ValueError("dataset version must be a non-empty string")
        if not isinstance(splits, Mapping) or not splits:
            raise ValueError("dataset must define at least one split")

        normalized: dict[str, list[dict[str, Any]]] = {}
        for split_name, cases in splits.items():
            if not isinstance(split_name, str) or not split_name.strip():
                raise ValueError("split names must be non-empty strings")
            if isinstance(cases, (str, bytes)) or not isinstance(cases, Sequence):
                raise TypeError(f"split {split_name!r} must be a sequence of mappings")
            if not cases:
                raise ValueError(f"split {split_name!r} must contain at least one case")
            normalized_cases = []
            for index, case in enumerate(cases):
                if not isinstance(case, Mapping):
                    raise TypeError(f"case {index} in split {split_name!r} must be a mapping")
                normalized_cases.append(dict(case))
            normalized[split_name] = normalized_cases

        if metadata is None:
            metadata = {}
        if not isinstance(metadata, Mapping):
            raise TypeError("metadata must be a mapping")

        split_json = {key: _canonical_json(value) for key, value in normalized.items()}
        metadata_json = _canonical_json(dict(metadata))
        payload = {
            "name": name,
            "version": version,
            "metadata": json.loads(metadata_json),
            "splits": {key: json.loads(value) for key, value in split_json.items()},
        }
        self.name = name
        self.version = version
        self._metadata_json = metadata_json
        self._split_json = split_json
        self.digest = hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()

    @property
    def metadata(self) -> dict[str, Any]:
        return json.loads(self._metadata_json)

    @property
    def split_names(self) -> tuple[str, ...]:
        return tuple(self._split_json)

    def cases(self, split: str) -> tuple[dict[str, Any], ...]:
        """Return a detached snapshot of cases in a named split."""
        try:
            values = json.loads(self._split_json[split])
        except KeyError as exc:
            raise KeyError(f"unknown dataset split: {split}") from exc
        return tuple(values)

    def __repr__(self) -> str:
        return f"DatasetVersion(name={self.name!r}, version={self.version!r}, digest={self.digest!r})"


class DatasetRegistry:
    """Explicit in-memory registry; versions are never silently overwritten."""

    def __init__(self) -> None:
        self._versions: dict[tuple[str, str], DatasetVersion] = {}

    def register(self, dataset: DatasetVersion) -> None:
        if not isinstance(dataset, DatasetVersion):
            raise TypeError("dataset must be a DatasetVersion")
        key = (dataset.name, dataset.version)
        if key in self._versions:
            raise ValueError(f"dataset version already registered: {dataset.name}@{dataset.version}")
        self._versions[key] = dataset

    def get(self, name: str, version: str) -> DatasetVersion:
        try:
            return self._versions[(name, version)]
        except KeyError as exc:
            raise KeyError(f"unknown dataset version: {name}@{version}") from exc

    def list_versions(self, name: str | None = None) -> tuple[DatasetVersion, ...]:
        values = self._versions.values()
        if name is not None:
            values = (item for item in values if item.name == name)
        return tuple(values)
