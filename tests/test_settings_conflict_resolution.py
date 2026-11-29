"""A stale settings save that clashes with a newer one can be resolved by choosing a side."""

import pytest
from fastapi.testclient import TestClient

from trajectory_remix.graph.storage import GraphStore
from trajectory_remix.graph.studio_api import create_studio_app


@pytest.fixture
def clashing(tmp_path):
    """Settings opened at revision 1, then log_cache_mib changed elsewhere (revision 2)."""
    GraphStore.initialize(tmp_path / "g.sqlite")
    app = create_studio_app(tmp_path / "g.sqlite", artifact_root=tmp_path / "exports")
    with TestClient(app) as c:
        c.headers["X-Remix-Token"] = app.state.csrf
        opened = c.get("/api/v1/settings").json()["settings"]
        theirs = dict(opened, log_cache_mib=opened["log_cache_mib"] + 10)
        saved = c.put("/api/v1/settings", json={"expected_revision": 1, "settings": theirs})
        assert saved.status_code == 200, saved.text
        yield c, opened


def _put(c, opened, **body):
    mine = dict(opened, log_cache_mib=opened["log_cache_mib"] + 5)
    return c.put("/api/v1/settings", json={"expected_revision": 1, "settings": mine} | body)


def test_settings_conflict_lists_values(clashing):
    c, opened = clashing
    response = _put(c, opened)
    assert response.status_code == 409
    assert [x["path"] for x in response.json()["conflicts"]] == [["log_cache_mib"]]


@pytest.mark.parametrize("keep", ["ours", "theirs"])
def test_resolved_settings_save_keeps_chosen_side(clashing, keep):
    c, opened = clashing
    response = _put(c, opened, resolutions=[{"path": ["log_cache_mib"], "keep": keep}])
    assert response.status_code == 200, response.text
    expected = opened["log_cache_mib"] + (5 if keep == "ours" else 10)
    assert c.get("/api/v1/settings").json()["settings"]["log_cache_mib"] == expected
