"""Every native tool call a model makes, from any endpoint, gets one job log line."""

from types import SimpleNamespace

import pytest
from test_graph_generation import finish, service, tool_message

from trajectory_remix.graph.tool_log import tool_lines


def tool_names(gen, job, phase):
    prefix = f"{phase} tool: "
    return [
        line["text"].split(prefix, 1)[1].split(" ", 1)[0]
        for line in gen.jobs.logs(job, limit=1000)["items"]
        if prefix in line["text"]
    ]


def test_lines_name_the_tool_and_where_it_ran_but_not_its_arguments():
    ticket = SimpleNamespace(job_id="j", trajectory_id="t1", endpoint="g")
    message = tool_message(("create_event", {"content": "SECRET_BODY"}), ("view_graph", {}))
    lines = tool_lines("assembly", message, ticket)
    assert lines == [
        "Assembly tool: create_event trajectory=t1 endpoint=g",
        "Assembly tool: view_graph trajectory=t1 endpoint=g",
    ]
    assert tool_lines("assistant", dict(role="assistant", content="hi"), ticket) == []


@pytest.mark.asyncio
async def test_assembly_and_review_tool_calls_are_logged(tmp_path):
    gen, _ = service(tmp_path, critical=False)
    job = gen.start([{"seed": 137}], {})
    await finish(gen, job)
    assembly_calls = tool_names(gen, job, "Assembly")
    assert assembly_calls[0] == "post_tool_schema" and assembly_calls[-1] == "signoff"
    assert "create_event" in assembly_calls
    assert tool_names(gen, job, "Review")[-1] == "signoff"
