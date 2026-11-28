"""MCP tasks to read and set one trajectory's metrics, and its split, with validation.

Values go through the same checks and provenance as the Editor's Metrics tab (MetricService):
category choices, label choices, whole-number targets. They are recorded with origin
``agent_annotation``. Set category, label and target metrics are pins for draft_graph and
sample_graph_metrics. Calculated and export metrics are read-only here.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from . import assistant_metrics
from .metrics import MetricService
from .models import DTO, JsonValue

ORIGIN = "agent_annotation"


class MetricsRead(DTO):
    id: str


class MetricSet(DTO):
    id: str
    expected_revision: int = Field(ge=1)
    key: str = Field(min_length=1)
    value: JsonValue = Field(
        description="A choice ID for a category, a list of choice IDs for labels, a whole number"
        " for a target, or any JSON for a note. null clears the value."
    )


class SplitSet(DTO):
    id: str
    expected_revision: int = Field(ge=1)
    split: Literal["Auto", "Train", "Development", "Test"] | None = Field(
        description="The trajectory's dataset split; null clears it (export then warns)."
    )


TASKS = {
    "view_graph_metrics": (
        MetricsRead,
        "Read one trajectory's metrics: each definition (kind, scope, choices, unit), its value,"
        " origin and status (available, stale or unavailable), whether it is writable, and the"
        " sampled target. Set categories, labels and targets are pins when sampling.",
    ),
    "set_graph_metric": (
        MetricSet,
        "Set or clear (null) one writable metric of a trajectory, checked against its choices."
        " Categories, labels and targets you set are kept when draft_graph or"
        " sample_graph_metrics samples the matrix. Calculated and export metrics are read-only.",
    ),
    "set_graph_split": (
        SplitSet,
        "Set a trajectory's dataset split (Auto, Train, Development or Test), or clear it.",
    ),
}


def _entry(studio, ident, key):
    settings = studio.store.settings().settings
    record = studio.store.read(ident)
    return record.revision, assistant_metrics.view(record.source, settings)["metrics"][key]


def call(studio, name, args):
    if name == "view_graph_metrics":
        record = studio.store.read(args.id)
        settings = studio.store.settings().settings
        return dict(revision=record.revision) | assistant_metrics.view(record.source, settings)
    if name == "set_graph_split":
        metadata = {"split": args.split}  # A null removes the key (RFC 7396).
        saved = studio.commands.patch(args.id, {"metadata": metadata}, args.expected_revision)
        return dict(revision=saved.record.revision, split=args.split)
    metrics = MetricService(studio.generation.sampler)
    spec = metrics.sampler.editor()["configuration"]["definitions"].get(args.key)
    if spec is None:
        raise ValueError(f"Unknown metric {args.key}; read view_graph_metrics for the keys")
    if spec["scope"] != "annotation":
        raise ValueError(f"Metric {args.key} is {spec['scope']}-calculated and read-only")
    if args.value is None:
        metrics.clear(args.id, args.expected_revision, args.key)
    else:
        metrics.annotate(args.id, args.expected_revision, args.key, args.value, ORIGIN)
    revision, entry = _entry(studio, args.id, args.key)
    return dict(revision=revision, metric=entry)
