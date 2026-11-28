"""Window headers and physical slot capacity follow the project settings."""

import json

import pytest
from test_graph_compiler import compile_source, emissions, event, profile, source
from tokenizers import Tokenizer

from trajectory_remix.graph.compiler import CompileError, GraphCompiler
from trajectory_remix.graph.models import ProjectSettings


def header_payload(c, s):
    tok = Tokenizer.from_str(json.dumps(profile().definition))
    tokens = [t for _, e in emissions(c, s) for t in e.tokens]
    return json.loads(tok.decode([t.id for t in tokens if t.header and t.control is None]))


def reasoning_source():
    return source(
        {"a": event("agent_text", "a", close_window=True)},
        windows={"a": dict(purpose="reasoning", agent_writable=True, reasoning_effort="low")},
    )


def test_header_omits_physical_slot_by_default():
    s = reasoning_source()
    c, _, _ = compile_source(s)
    assert header_payload(c, s) == {"purpose": "reasoning", "reasoning_effort": "low"}


def test_header_slot_setting_writes_the_physical_slot_first():
    s = reasoning_source()
    c = GraphCompiler(profile(), settings=ProjectSettings(header_slot=True), seed=3)
    columns, meta = c.compile(s)
    slot = int(columns["window_slots"][meta["logical_windows"].index("a")])
    payload = header_payload(c, s)
    assert list(payload) == ["slot", "purpose", "reasoning_effort"]
    assert payload["slot"] == slot


def test_physical_slots_setting_limits_open_windows():
    s = source({w: event("external_text", w) for w in "abc"})
    assert GraphCompiler(profile(), settings=ProjectSettings(physical_slots=4)).active_limit == 3
    GraphCompiler(profile(), settings=ProjectSettings(physical_slots=4)).compile(s)
    with pytest.raises(CompileError, match="3 physical slots"):
        GraphCompiler(profile(), settings=ProjectSettings(physical_slots=3)).compile(s)


def test_explicit_active_limit_overrides_settings():
    c = GraphCompiler(profile(), settings=ProjectSettings(physical_slots=4), active_limit=10)
    assert c.active_limit == 10
