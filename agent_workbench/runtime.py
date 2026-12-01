"""Run one conversation using a replaceable model and a fixed tool registry."""

import json
from typing import Any, Callable, Mapping, Optional, Protocol, Sequence

from .tools import Tool

Message = dict[str, Any]
EventSink = Callable[[Message], None]


class Model(Protocol):
    def respond(self, messages: Sequence[Message], tools: Sequence[Tool]) -> Message:
        ...


class AgentError(RuntimeError):
    pass


def run(
    prompt: str, model: Model, tools: Mapping[str, Tool], max_turns: int = 8,
    *, on_event: Optional[EventSink] = None,
) -> str:
    if on_event is None:
        on_event = discard_event
    on_event({"event": "run_started", "max_turns": max_turns})
    try:
        answer = _run(prompt, model, tools, max_turns, on_event)
    except Exception as error:
        on_event({"event": "run_failed", "error_type": type(error).__name__})
        raise
    on_event({"event": "run_completed"})
    return answer


def discard_event(event: Message) -> None:
    pass


def _run(
    prompt: str, model: Model, tools: Mapping[str, Tool],
    max_turns: int, on_event: EventSink,
) -> str:
    messages = [
        {"role": "system", "content": "Answer the user in their language. Use tools when helpful."},
        {"role": "user", "content": prompt},
    ]
    for turn in range(1, max_turns + 1):
        response = model.respond(messages, tuple(tools.values()))
        calls = response.get("tool_calls") or []
        if not calls:
            answer = response.get("content")
            if not isinstance(answer, str) or not answer.strip():
                raise AgentError("The model returned no answer.")
            return answer
        if len(calls) > 8:
            raise AgentError("The model exceeded the tool call limit for one turn.")
        messages.append(response)
        for call in calls:
            function = call["function"]
            name = function["name"]
            event = {"turn": turn, "tool": name, "call_id": call["id"]}
            on_event({"event": "tool_started", **event})
            tool = tools.get(name)
            if tool is None:
                result = {"error": "Unknown tool"}
            else:
                try:
                    result = tool.invoke(json.loads(function["arguments"]))
                except ValueError as error:
                    result = {"error": str(error)}
            on_event({"event": "tool_finished", **event, "ok": "error" not in result})
            messages.append({
                "role": "tool",
                "tool_call_id": call["id"],
                "content": json.dumps(result, ensure_ascii=False),
            })
    raise AgentError("The agent reached its model turn limit.")
