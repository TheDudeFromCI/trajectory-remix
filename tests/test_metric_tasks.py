"""MCP metric tools: read and set metrics with validation; no raw source patching."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from test_graph_generation import Fake, settings

from trajectory_remix.graph.storage import GraphStore
from trajectory_remix.graph.studio_api import create_studio_app


@pytest.fixture
def client(tmp_path):
    path = tmp_path / "api.sqlite"
    GraphStore.initialize(path, settings(fast=False))
    app = create_studio_app(path, provider=Fake())
    with TestClient(app) as client:
        client.headers["X-Remix-Token"] = app.state.csrf
        yield client


def mcp(client, name, **arguments):
    return client.post("/api/mcp/call", json={"name": name, "arguments": arguments})


def created(client):
    source = dict(
        format="kidra-trajectory-graph/1",
        id=str(uuid4()),
        windows={"reason": {"purpose": "reasoning", "agent_writable": True}},
        events={},
        metadata=dict(stage=-3),
    )
    record = client.post("/api/v1/trajectories", json=source).json()
    return record["source"]["id"], record["revision"]


def test_raw_patching_is_not_offered(client):
    tools = {t["name"] for t in client.get("/api/mcp/tools").json()["tools"]}
    assert not {"patch_graph", "patch_graph_event"} & tools
    assert {"view_graph_metrics", "set_graph_metric", "set_graph_split"} <= tools
    assert mcp(client, "patch_graph", id="x", expected_revision=1, patch={}).status_code == 422


def test_set_metrics_are_checked_recorded_and_used_as_pins(client):
    ident, revision = created(client)
    view = mcp(client, "view_graph_metrics", id=ident).json()
    assert view["revision"] == revision
    stakes = view["metrics"]["stakes"]
    assert stakes["status"] == "unavailable" and stakes["writable"] and "high" in stakes["choices"]
    assert not view["metrics"]["authored_windows"]["writable"]

    done = mcp(
        client, "set_graph_metric", id=ident, expected_revision=revision, key="stakes", value="high"
    )
    assert done.status_code == 200, done.text
    metric = done.json()["metric"]
    assert metric["value"] == "high" and metric["status"] == "available"
    assert metric["origin"] == "agent_annotation"
    revision = done.json()["revision"]

    count = mcp(
        client,
        "set_graph_metric",
        id=ident,
        expected_revision=revision,
        key="suggested_task_count",
        value=9,
    )
    assert count.status_code == 200, count.text
    revision = count.json()["revision"]

    sampled = mcp(client, "sample_graph_metrics", id=ident, expected_revision=revision, seed=2)
    assert sampled.status_code == 200, sampled.text
    assert "stakes" not in sampled.json()["filled"], "a set metric is a pin"
    values = client.get(f"/api/v1/metrics/trajectories/{ident}").json()["values"]
    assert values["stakes"]["observation"]["value"] == "high"
    assert values["suggested_task_count"]["observation"]["value"] == 9

    cleared = mcp(
        client,
        "set_graph_metric",
        id=ident,
        expected_revision=sampled.json()["revision"],
        key="stakes",
        value=None,
    )
    assert cleared.json()["metric"]["status"] == "unavailable"


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("domain", "not_a_domain", "Unknown category"),
        ("event_tags", ["no_such_tag"], "Unknown labels"),
        ("suggested_task_count", 2.5, "whole numbers"),
        ("suggested_task_count", -1, "whole numbers"),
        ("authored_windows", 3, "read-only"),
        ("no_such_metric", 1, "Unknown metric"),
    ],
)
def test_invalid_metric_values_are_refused(client, key, value, message):
    ident, revision = created(client)
    response = mcp(
        client, "set_graph_metric", id=ident, expected_revision=revision, key=key, value=value
    )
    assert response.status_code == 422 and message in response.text
    assert client.get(f"/api/v1/trajectories/{ident}").json()["revision"] == revision


def test_split_is_set_and_cleared_with_a_fixed_choice(client):
    ident, revision = created(client)
    done = mcp(client, "set_graph_split", id=ident, expected_revision=revision, split="Auto")
    assert done.status_code == 200, done.text
    assert (
        client.get(f"/api/v1/trajectories/{ident}").json()["source"]["metadata"]["split"] == "Auto"
    )
    bad = mcp(
        client,
        "set_graph_split",
        id=ident,
        expected_revision=done.json()["revision"],
        split="Holdout",
    )
    assert bad.status_code == 422
    cleared = mcp(
        client, "set_graph_split", id=ident, expected_revision=done.json()["revision"], split=None
    )
    assert cleared.status_code == 200
    assert "split" not in client.get(f"/api/v1/trajectories/{ident}").json()["source"]["metadata"]
