"""The compiled window header carries only the window's purpose and reasoning effort."""

import json

from test_graph_compiler import compile_source, emissions, event, profile, source
from tokenizers import Tokenizer


def header_payload(tokens):
    tok = Tokenizer.from_str(json.dumps(profile().definition))
    literal = [t.id for t in tokens if t.header and t.control is None]
    return json.loads(tok.decode(literal))


def test_header_omits_physical_slot():
    s = source(
        {"a": event("agent_text", "a", close_window=True)},
        windows={"a": dict(purpose="reasoning", agent_writable=True, reasoning_effort="low")},
    )
    c, _, _ = compile_source(s)
    tokens = [t for _, e in emissions(c, s) for t in e.tokens]
    assert header_payload(tokens) == {"purpose": "reasoning", "reasoning_effort": "low"}
