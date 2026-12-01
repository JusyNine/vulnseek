"""Compose the model, runtime and built-in tools for application entry points."""

from typing import Mapping, Optional

from .models import ChatModel, DemoModel
from .runtime import EventSink, Model, run
from .tools import WORD_COUNT


def create_model(*, demo: bool, env: Mapping[str, str]) -> Model:
    if demo:
        return DemoModel()
    base_url = env.get("AGENT_BASE_URL")
    model_name = env.get("AGENT_MODEL")
    api_key = env.get("AGENT_API_KEY")
    if not (base_url and model_name and api_key):
        raise ValueError("Set AGENT_BASE_URL, AGENT_MODEL, and AGENT_API_KEY, or use --demo.")
    return ChatModel(base_url, model_name, api_key)


def run_agent(prompt: str, model: Model, *, on_event: Optional[EventSink] = None) -> str:
    tools = {WORD_COUNT.name: WORD_COUNT}
    return run(prompt, model, tools, on_event=on_event)
