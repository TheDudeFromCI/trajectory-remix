"""One job log line per native tool call a model makes, from any endpoint.

Only the tool name and where it ran are logged, never the arguments: job logs do not
carry prompts or model output. The editor reads "Assistant tool: <name>" lines to show
"Running <tool>", so the tool name always follows the "<Phase> tool: " prefix directly.
"""

from .progress import label


def tool_lines(phase, message, ticket):
    """The log lines for every tool call in one provider reply."""
    where = f"trajectory={label(ticket.trajectory_id)} endpoint={label(ticket.endpoint)}"
    return [
        f"{label(phase).capitalize()} tool: {label(call['function']['name'])} {where}"
        for call in message.get("tool_calls", [])
    ]


def log_tool_calls(jobs, phase, message, ticket):
    for line in tool_lines(phase, message, ticket):
        jobs.progress(ticket.job_id, line)
