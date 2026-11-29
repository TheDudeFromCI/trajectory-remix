"""A settings save can force past a revision conflict, overwriting the latest settings."""

from fastapi.testclient import TestClient

from trajectory_remix.graph.storage import GraphStore
from trajectory_remix.graph.studio_api import create_studio_app


def _client(tmp_path):
    GraphStore.initialize(tmp_path / "g.sqlite")
    app = create_studio_app(tmp_path / "g.sqlite", artifact_root=tmp_path / "exports")
    client = TestClient(app)
    client.headers["X-Remix-Token"] = app.state.csrf
    return client


def test_force_save_overwrites_a_newer_save(tmp_path):
    with _client(tmp_path) as c:
        opened = c.get("/api/v1/settings").json()["settings"]
        theirs = dict(opened, log_cache_mib=opened["log_cache_mib"] + 10)
        assert c.put(
            "/api/v1/settings", json={"expected_revision": 1, "settings": theirs}
        ).is_success
        mine = dict(opened, log_cache_mib=opened["log_cache_mib"] + 5)
        body = {"expected_revision": 1, "settings": mine}
        assert c.put("/api/v1/settings", json=body).status_code == 409
        forced = c.put("/api/v1/settings", json=body | {"force": True})
        assert forced.status_code == 200, forced.text
        assert forced.json()["revision"] == 3
        assert (
            c.get("/api/v1/settings").json()["settings"]["log_cache_mib"] == mine["log_cache_mib"]
        )


def test_force_save_accepts_an_unknown_revision(tmp_path):
    with _client(tmp_path) as c:
        opened = c.get("/api/v1/settings").json()["settings"]
        body = {"expected_revision": 999, "settings": opened, "force": True}
        assert c.put("/api/v1/settings", json=body).status_code == 200
