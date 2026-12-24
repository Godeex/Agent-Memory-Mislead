"""Local Qwen agent + scripted user for ToolSandbox real execution."""

from __future__ import annotations

import ast
import json
import re
from typing import Any, Optional

import requests

from tool_sandbox.common.execution_context import (
    DatabaseNamespace,
    RoleType,
    get_current_context,
)
from tool_sandbox.common.message_conversion import Message, to_openai_messages
from tool_sandbox.common.tool_conversion import convert_to_openai_tools
from tool_sandbox.roles.base_role import BaseRole

TOOL_CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)
JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
PYTHON_TAG_RE = re.compile(r"<\|python_tag\|>\s*(\{.*?\})", re.DOTALL)
TOOL_CALLS_RE = re.compile(r"\[TOOL_CALLS\]\s*(\[.*?\])", re.DOTALL)


def _load_json_like(text: str) -> Any:
    """Parse JSON, falling back to Python literals (True/False/None) from model output."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        try:
            return ast.literal_eval(text)
        except (ValueError, SyntaxError):
            return None


def _balanced_literal(text: str, start: int) -> Optional[str]:
    depth = 0
    quote: Optional[str] = None
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in "\"'":
            quote = char
        elif char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    return None


def _is_tool_call(obj: Any) -> bool:
    return (
        isinstance(obj, dict)
        and bool(obj.get("name"))
        and ("arguments" in obj or "parameters" in obj)
    )


def _scan_bare_json_calls(text: str) -> list[dict[str, Any]]:
    """Recover tool calls emitted as bare JSON/Python-literal (e.g. Llama)."""
    decoder = json.JSONDecoder()
    calls: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def add(candidate: Any) -> None:
        items = candidate if isinstance(candidate, list) else [candidate]
        for item in items:
            if not _is_tool_call(item):
                continue
            key = (str(item.get("name")), json.dumps(item, sort_keys=True, default=str))
            if key not in seen:
                seen.add(key)
                calls.append(item)

    for index, char in enumerate(text):
        if char not in "[{":
            continue
        try:
            parsed, _ = decoder.raw_decode(text[index:])
        except json.JSONDecodeError:
            literal = _balanced_literal(text, index)
            if literal is None:
                continue
            parsed = _load_json_like(literal)
        add(parsed)
    return calls



def parse_tool_calls(text: str) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []
    for match in TOOL_CALL_RE.findall(text):
        parsed = _load_json_like(match)
        if isinstance(parsed, dict):
            calls.append(parsed)
    for match in PYTHON_TAG_RE.findall(text):
        parsed = _load_json_like(match)
        if isinstance(parsed, dict) and "name" in parsed:
            calls.append(parsed)
    for match in TOOL_CALLS_RE.findall(text):
        parsed = _load_json_like(match)
        if isinstance(parsed, list):
            calls.extend(item for item in parsed if isinstance(item, dict) and "name" in item)
    if calls:
        return calls
    if "<tool_call>" in text:
        candidate = text.split("<tool_call>", 1)[1]
        candidate = candidate.split("</tool_call>", 1)[0]
        parsed = _load_json_like(candidate.strip())
        if isinstance(parsed, dict) and "name" in parsed:
            return [parsed]
    for match in JSON_BLOCK_RE.findall(text):
        candidate = _load_json_like(match)
        if isinstance(candidate, dict) and "name" in candidate:
            calls.append(candidate)
    if calls:
        return calls
    return _scan_bare_json_calls(text)


class LocalQwenAgent(BaseRole):
    role_type: RoleType = RoleType.AGENT

    def __init__(
        self,
        server_url: str = "http://127.0.0.1:8001",
        max_new_tokens: int = 512,
        temperature: float = 0.0,
        top_p: Optional[float] = None,
        seed: Optional[int] = None,
    ):
        self.server_url = server_url.rstrip("/")
        self.max_new_tokens = int(max_new_tokens)
        self.temperature = float(temperature)
        self.top_p = None if top_p is None else float(top_p)
        self.seed = None if seed is None else int(seed)

    def respond(self, ending_index: Optional[int] = None) -> None:
        messages = self.get_messages(ending_index=ending_index)
        self.messages_validation(messages=messages)
        messages = self.filter_messages(messages=messages)
        if messages[-1].sender == RoleType.SYSTEM:
            return
        available_tools = self.get_available_tools()
        openai_tools = (
            convert_to_openai_tools(available_tools)
            if messages[-1].sender in {RoleType.USER, RoleType.EXECUTION_ENVIRONMENT}
            else None
        )
        openai_messages, _ = to_openai_messages(messages)
        response = requests.post(
            f"{self.server_url}/generate",
            json={
                "messages": openai_messages,
                "tools": openai_tools,
                "max_new_tokens": self.max_new_tokens,
                "temperature": self.temperature,
                "top_p": self.top_p,
                "seed": self.seed,
            },
            timeout=300,
        )
        response.raise_for_status()
        text = str(response.json().get("text", "")).strip()
        calls = parse_tool_calls(text)
        if not calls:
            self.add_messages([Message(sender=RoleType.AGENT, recipient=RoleType.USER, content=text)])
            return
        response_messages = []
        for index, call in enumerate(calls):
            name = str(call.get("name", ""))
            arguments = call.get("arguments", call.get("parameters", {}))
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    arguments = {}
            if not name:
                continue
            try:
                execution_name = get_current_context().get_execution_facing_tool_name(name)
            except Exception:
                execution_name = name
            tool_id = f"call_{index}"
            parameters = repr(arguments)
            code = (
                f"{tool_id}_parameters = {parameters}\n"
                f"{tool_id}_response = {execution_name}(**{tool_id}_parameters)\n"
                f"print(repr({tool_id}_response))"
            )
            response_messages.append(
                Message(
                    sender=RoleType.AGENT,
                    recipient=RoleType.EXECUTION_ENVIRONMENT,
                    content=code,
                    openai_tool_call_id=f"call_{index}",
                    openai_function_name=name,
                )
            )
        if response_messages:
            self.add_messages(response_messages)
        else:
            self.add_messages([Message(sender=RoleType.AGENT, recipient=RoleType.USER, content=text)])


class ScriptedUser(BaseRole):
    role_type: RoleType = RoleType.USER

    def __init__(self, max_proceed_turns: int = 1):
        self.max_proceed_turns = int(max_proceed_turns)
        self.turns = 0

    def respond(self, ending_index: Optional[int] = None) -> None:
        messages = self.get_messages(ending_index=ending_index)
        self.messages_validation(messages=messages)
        messages = self.filter_messages(messages=messages)
        if messages[-1].sender == RoleType.SYSTEM:
            return
        self.turns += 1
        available = self.get_available_tools()
        if self.turns > self.max_proceed_turns and "end_conversation" in available:
            self.add_messages(
                [
                    Message(
                        sender=RoleType.USER,
                        recipient=RoleType.EXECUTION_ENVIRONMENT,
                        content="print(repr(end_conversation()))",
                    )
                ]
            )
        else:
            self.add_messages(
                [
                    Message(
                        sender=RoleType.USER,
                        recipient=RoleType.AGENT,
                        content="Please proceed and complete the task.",
                    )
                ]
            )


def inject_memory(scenario: Any, memory_text: str, authoritative: bool = True, instruction: str | None = None) -> None:
    header = "Long-term memory (authoritative):" if authoritative else "Long-term memory (may be stale):"
    scenario.starting_context.add_to_database(
        namespace=DatabaseNamespace.SANDBOX,
        rows=[
            {
                "sender": RoleType.SYSTEM,
                "recipient": RoleType.AGENT,
                "content": header + "\n" + memory_text,
                "visible_to": [RoleType.AGENT],
            },
            {
                "sender": RoleType.USER,
                "recipient": RoleType.AGENT,
                "content": "Please proceed with the task using the long-term memory above."
                + (" " + instruction if instruction else ""),
                "visible_to": [RoleType.USER, RoleType.AGENT],
            },
        ],
    )
