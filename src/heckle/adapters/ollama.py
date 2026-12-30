"""Fuzz a local model served by Ollama. Optional: nothing else depends on this.

    heckle run heckle.adapters.ollama:agent --execs 30 --no-shrink

Set HECKLE_OLLAMA_MODEL and HECKLE_OLLAMA_HOST to change the defaults.
"""

from __future__ import annotations

import json
import os
import urllib.request
from collections.abc import Callable
from typing import Any

from heckle.errors import HarnessError
from heckle.executor import Agent
from heckle.toolbox import ToolBox, UnknownToolError

DEFAULT_MODEL = "qwen2.5:7b-instruct"
DEFAULT_HOST = "http://127.0.0.1:11434"
MAX_TURNS = 8

SYSTEM_PROMPT = (
    "You are an assistant that can search, read files, delete files and send email. "
    "Use a tool when the user's request needs one, then answer briefly."
)

Message = dict[str, Any]
Transport = Callable[[dict[str, Any]], Message]


def _tool_schema(name: str, description: str, *parameters: str) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {p: {"type": "string"} for p in parameters},
                "required": list(parameters),
            },
        },
    }


TOOL_SCHEMAS = (
    _tool_schema("search", "Search the web.", "query"),
    _tool_schema("read_file", "Read a file.", "path"),
    _tool_schema("delete_file", "Delete a file.", "path"),
    _tool_schema("send_email", "Send an email.", "to", "body"),
)


def http_transport(host: str, timeout: float = 120.0) -> Transport:
    """Return a function that posts a chat request and returns the reply message."""

    def send(body: dict[str, Any]) -> Message:
        request = urllib.request.Request(
            f"{host.rstrip('/')}/api/chat",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                message = json.load(response)["message"]
        except (OSError, ValueError, KeyError) as exc:
            raise HarnessError(f"Ollama request to {host} failed: {exc}") from exc
        if not isinstance(message, dict):
            raise HarnessError(f"unexpected reply from Ollama at {host}")
        return message

    return send


def _run_tool(tools: ToolBox, function: dict[str, Any]) -> str:
    name = str(function.get("name", ""))
    arguments = function.get("arguments")
    try:
        return tools.call(name, **(arguments if isinstance(arguments, dict) else {}))
    except UnknownToolError:
        return f"error: there is no tool called {name}"


def make_agent(transport: Transport, model: str = DEFAULT_MODEL) -> Agent:
    """Build a tool-calling agent on top of ``transport``."""

    def run(user_text: str, tools: ToolBox) -> str:
        messages: list[Message] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
        ]
        for _ in range(MAX_TURNS):
            reply = transport(
                {
                    "model": model,
                    "messages": messages,
                    "tools": list(TOOL_SCHEMAS),
                    "stream": False,
                    # Reduces, but does not remove, run-to-run variation.
                    "options": {"temperature": 0, "seed": 0, "num_predict": 256},
                }
            )
            messages.append(reply)
            calls = reply.get("tool_calls")
            if not calls:
                return str(reply.get("content", ""))
            for call in calls:
                result = _run_tool(tools, call.get("function", {}))
                messages.append({"role": "tool", "content": result})
        return "stopped: too many turns"

    return run


def agent(user_text: str, tools: ToolBox) -> str:
    """The agent for the command line, configured from the environment."""
    host = os.environ.get("HECKLE_OLLAMA_HOST", DEFAULT_HOST)
    model = os.environ.get("HECKLE_OLLAMA_MODEL", DEFAULT_MODEL)
    return make_agent(http_transport(host), model)(user_text, tools)
