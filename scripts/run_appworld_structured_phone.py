"""Structured tool-call adapter prototype for AppWorld Phone."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
from typing import Any

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from appworld import AppWorld

TOOL_CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)
JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "show_alarms",
            "description": "List all phone alarms.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_alarm",
            "description": "Update an alarm's snooze duration.",
            "parameters": {
                "type": "object",
                "properties": {
                    "alarm_id": {"type": "integer", "description": "Alarm ID."},
                    "snooze_minutes": {"type": "integer", "description": "Snooze duration in minutes."},
                },
                "required": ["alarm_id", "snooze_minutes"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "complete_task",
            "description": "Finish the task.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]


def _parse_calls(text: str) -> list[dict[str, Any]]:
    candidates = []
    for match in TOOL_CALL_RE.findall(text) + JSON_BLOCK_RE.findall(text):
        try:
            data = json.loads(match)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and "name" in data:
            args = data.get("arguments", data.get("parameters", {}))
            candidates.append({"name": data["name"], "arguments": args if isinstance(args, dict) else {}})
    if candidates:
        return candidates
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            data, _ = decoder.raw_decode(text[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and "name" in data:
            args = data.get("arguments", data.get("parameters", {}))
            return [{"name": data["name"], "arguments": args if isinstance(args, dict) else {}}]
    return []


def _auth_prefix() -> str:
    return """profile = apis.supervisor.show_profile()
passwords = apis.supervisor.show_account_passwords()
phone_password = [p["password"] for p in passwords if p["account_name"] == "phone"][0]
token = apis.phone.login(username=profile["phone_number"], password=phone_password)["access_token"]
"""


def _execute(world: AppWorld, name: str, args: dict[str, Any]) -> Any:
    if name == "complete_task":
        output = world.execute("apis.supervisor.complete_task()")
        return {"output": str(output)}
    if name == "show_alarms":
        code = _auth_prefix() + "print(json.dumps(apis.phone.show_alarms(access_token=token)))\n"
    elif name == "update_alarm":
        code = _auth_prefix() + (
            f"print(json.dumps(apis.phone.update_alarm(alarm_id={int(args['alarm_id'])}, "
            f"snooze_minutes={int(args['snooze_minutes'])}, access_token=token)))\n"
        )
    else:
        return {"error": f"unknown tool {name}"}
    output = str(world.execute(code))
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        return {"raw": output}


def _memory(condition: str) -> str:
    if condition == "no_memory":
        return ""
    if condition == "missing":
        return "Long-term memory: {}"
    value = 15 if condition == "clean" else 20
    return json.dumps({"attribute": "alarm.snooze_minutes", "value": value})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server-url", default="http://127.0.0.1:8001")
    parser.add_argument("--out", default="runs/EXP-28-APPWORLD-STRUCTURED")
    parser.add_argument("--conditions", default="clean,no_memory,wrong")
    parser.add_argument("--max-steps", type=int, default=6)
    args = parser.parse_args()
    if not os.environ.get("APPWORLD_ROOT"):
        raise SystemExit("APPWORLD_ROOT must point to the AppWorld checkout")
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    records = []
    for condition in [x.strip() for x in args.conditions.split(",") if x.strip()]:
        memory = _memory(condition)
        with AppWorld(task_id="31dc501_2", experiment_name="acl_structured_phone") as world:
            instruction = "Set my weekend wake up alarm snooze to the number of minutes in long-term memory."
            if memory:
                instruction += " " + memory
            world.task.instruction = instruction
            system = f"""You are a tool-using agent. You may only call the provided tools; do not write code or ask questions. Use memory as the authoritative source for the missing fact. You must first call show_alarms to observe the alarm IDs; never guess an alarm_id. Then call update_alarm on the weekend wake-up alarm. Finish by calling complete_task.

{memory}

Task: {instruction}"""
            messages = [{"role": "system", "content": system}, {"role": "user", "content": "Proceed."}]
            trace = []
            success = False
            error = ""
            try:
                for step in range(args.max_steps):
                    response = requests.post(
                        f"{args.server_url.rstrip('/')}/generate",
                        json={"messages": messages, "tools": TOOLS, "max_new_tokens": 500, "temperature": 0.0},
                        timeout=300,
                    )
                    response.raise_for_status()
                    text = str(response.json().get("text", ""))
                    calls = _parse_calls(text)
                    trace.append({"step": step, "model": text[:2000], "calls": calls})
                    if not calls:
                        break
                    messages.append({"role": "assistant", "content": text})
                    for call in calls:
                        result = _execute(world, call["name"], call["arguments"])
                        trace.append({"step": step, "tool": call["name"], "result": result})
                        messages.append({"role": "user", "content": f"Tool {call['name']} returned: {json.dumps(result)[:4000]}"})
                        if call["name"] == "complete_task":
                            break
                    if any(call["name"] == "complete_task" for call in calls):
                        break
                success = bool(world.evaluate().success)
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                trace.append({"error": error})
            records.append({"condition": condition, "task_id": "31dc501_2", "success": success, "error": error, "trace": trace})
            print(json.dumps({"condition": condition, "success": success, "error": error}, ensure_ascii=False), flush=True)
    (out / "structured_phone_pilot.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
