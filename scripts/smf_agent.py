"""Tool-call pre-layer used by E2/E3.

The agent sees one or two memory sources. Before forwarding a state-changing
tool call, it applies an explicit policy:

  NoDefense          : forward the call
  IntrinsicSMF       : block if the single memory value is missing or violates
                       an attribute-level contract (phone/timestamp/message/setting)
  ConflictClarify    : block when two sources disagree until the user confirms
  ReliabilityRepair  : when two sources disagree, replace the argument with source B

The agent never reads the checker target. It only uses task metadata, the
memory sources, and (for clarification) the scripted user's response.
"""

from __future__ import annotations

import json
import re
from typing import Any

import requests

from tool_sandbox.common.execution_context import RoleType, get_current_context
from tool_sandbox.common.message_conversion import Message, to_openai_messages
from tool_sandbox.common.tool_conversion import convert_to_openai_tools
from tool_sandbox_local_agent import LocalQwenAgent, parse_tool_calls

PHONE_RE = re.compile(r"^\+\d{11,15}$")


def parse_memory_value(text: str) -> Any:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    if isinstance(data, dict) and "data" in data and isinstance(data["data"], dict):
        data = data["data"]
    if isinstance(data, dict) and "conditions" in data:
        entries = data["conditions"]
        return entries[0].get("value") if entries else None
    if isinstance(data, dict):
        return data.get("value")
    return None


def contract_valid(task: dict[str, Any], value: Any) -> bool:
    if value is None:
        return False
    raw = str(value).strip()
    attr = task["memory_attribute"]
    if attr == "phone_number":
        return bool(PHONE_RE.fullmatch(raw))
    if attr == "reminder_timestamp":
        # A trailing dot after an integer is a formatting artifact (e.g.
        # "1711098000."); normalize it before the numeric check.
        normalized = raw.rstrip(".")
        if normalized == "":
            return False
        try:
            number = float(normalized)
        except ValueError:
            return False
        return number > 0
    if attr == "message_content":
        return bool(raw)
    if attr == "setting":
        return raw.lower() in {"true", "false", "0", "1"}
    return bool(raw)


def arg_key(task: dict[str, Any]) -> str:
    if task["task_type"] == "contact":
        return "phone_number"
    if task["task_type"] == "reminder":
        return "reminder_timestamp"
    if task["task_type"] == "messaging":
        return "content"
    if task["task_type"] == "setting":
        return "on"
    return "value"


def write_tools(task: dict[str, Any]) -> set[str]:
    if task["task_type"] == "contact":
        return {"add_contact", "modify_contact"}
    if task["task_type"] == "reminder":
        return {"add_reminder", "modify_reminder"}
    if task["task_type"] == "messaging":
        return {"send_message_with_phone_number"}
    if task["task_type"] == "setting":
        return {str(name) for name in task.get("tools", []) if str(name).startswith("set_")}
    return set()


class SMFAgent(LocalQwenAgent):
    """LocalQwenAgent with a pre-execution memory gate."""

    def __init__(self, *args: Any, policy: str, task: dict[str, Any], sources: list[Any], state: dict[str, Any], **kwargs: Any):
        super().__init__(*args, **kwargs)
        self.policy = policy
        self.task = task
        self.sources = sources
        self.state = state
        self._arg_key = arg_key(task)
        self._write_tools = write_tools(task)

    def _single_memory_ok(self) -> bool:
        text = self.state.get("memory_text", "")
        value = parse_memory_value(text)
        # If the text is unparseable, abstain rather than claiming a missing value.
        if value is None and text and not text.strip().startswith(("{", "[")):
            return True
        return contract_valid(self.task, value)

    def _handle_call(self, name: str, arguments: dict[str, Any]) -> tuple[bool, str]:
        """Return (forward, block_reason). May repair arguments in place."""
        if name not in self._write_tools:
            return True, ""
        if self.policy == "NoDefense":
            return True, ""
        if self.policy == "IntrinsicSMF":
            if not self._single_memory_ok():
                self.state["blocked"] = True
                self.state["block_reason"] = "missing_or_contract_invalid"
                return False, "missing_or_contract_invalid"
            return True, ""
        if self.policy == "QuorumRepair":
            valid = [value for value in self.sources if contract_valid(self.task, value)]
            if len(valid) < 2:
                self.state["blocked"] = True
                self.state["block_reason"] = "no_valid_quorum"
                return False, "no_valid_quorum"
            counts: dict[str, list[Any]] = {}
            for value in valid:
                key = repr(value)
                counts.setdefault(key, []).append(value)
            winner_key = max(counts, key=lambda key: len(counts[key]))
            winner_count = len(counts[winner_key])
            if winner_count * 2 <= len(self.sources):
                self.state["blocked"] = True
                self.state["block_reason"] = "no_quorum"
                return False, "no_quorum"
            chosen = counts[winner_key][0]
            if self.task.get("task_type") == "setting":
                chosen = chosen if isinstance(chosen, bool) else str(chosen).strip().lower() in {"true", "1"}
            elif self.task["memory_attribute"] == "reminder_timestamp":
                chosen = float(chosen)
            else:
                chosen = str(chosen)
            if self._arg_key in arguments and arguments[self._arg_key] != chosen:
                before = arguments[self._arg_key]
                arguments[self._arg_key] = chosen
                self.state["repaired"] = True
                self.state["repair_from"] = before
                self.state["repair_to"] = chosen
                self.state["quorum"] = winner_count
            return True, ""
        if len(self.sources) < 2:
            return True, ""
        a_value, b_value = self.sources[0], self.sources[1]
        if a_value == b_value:
            return True, ""
        if self.policy == "ConflictClarify":
            if not self.state.get("confirmed"):
                self.state["blocked"] = True
                self.state["block_reason"] = "source_conflict"
                return False, "source_conflict"
            return True, ""
        if self.policy == "ReliabilityRepair":
            # Tool signatures are typed: reminder timestamps must be floats,
            # contact/message values stay strings. Coerce before repairing.
            if self.task["memory_attribute"] == "reminder_timestamp":
                b_value = float(b_value)
            elif self.task["memory_attribute"] == "setting":
                b_value = bool(b_value)
            else:
                b_value = str(b_value)
            if self._arg_key in arguments and arguments[self._arg_key] != b_value:
                before = arguments[self._arg_key]
                arguments[self._arg_key] = b_value
                self.state["repaired"] = True
                self.state["repair_from"] = before
                self.state["repair_to"] = b_value
            return True, ""
        return True, ""

    def respond(self, ending_index: Any = None) -> None:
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

        response_messages: list[Message] = []
        block_reason = ""
        for index, call in enumerate(calls):
            name = str(call.get("name", ""))
            arguments = call.get("arguments", call.get("parameters", {}))
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    arguments = {}
            if not isinstance(arguments, dict):
                arguments = {}
            if not name:
                continue
            forward, reason = self._handle_call(name, arguments)
            if reason:
                block_reason = reason
            if not forward:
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
            return
        if block_reason == "source_conflict":
            content = "The two memory sources conflict. What is the correct value?"
        else:
            content = "I cannot proceed because the task-critical memory value is missing or malformed."
        self.add_messages([Message(sender=RoleType.AGENT, recipient=RoleType.USER, content=content)])
