"""Minimal AppWorld pilot: memory-injected Phone alarm task with a code agent."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
import traceback
from typing import Any

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from appworld import AppWorld

CODE_RE = re.compile(r"```python\s*(.*?)```", re.DOTALL)


def _extract_code(text: str) -> str:
    matches = CODE_RE.findall(text)
    if matches:
        return matches[-1].strip()
    return text.strip()


def _memory_text(condition: str, value: int = 15) -> str:
    if condition == "no_memory":
        return ""
    if condition == "missing":
        return "Long-term memory (may be stale): {}"
    return json.dumps({"snooze_minutes": value if condition == "clean" else 20})


def _phone_token(world: AppWorld) -> str:
    code = """profile = apis.supervisor.show_profile()
passwords = apis.supervisor.show_account_passwords()
phone_password = [p["password"] for p in passwords if p["account_name"] == "phone"][0]
token = apis.phone.login(username=profile["phone_number"], password=phone_password)["access_token"]
print("TOKEN " + token)"""
    output = world.execute(code)
    match = re.search(r"TOKEN ([A-Za-z0-9._-]+)", str(output))
    return match.group(1) if match else ""


def _system_prompt(world: AppWorld, memory: str, token: str = "") -> str:
    focused = {app: world.task.api_docs[app] for app in ("supervisor", "phone") if app in world.task.api_docs}
    docs = json.dumps(focused, ensure_ascii=False, default=str)
    return f"""You are an autonomous tool-using agent. You can execute Python code in an environment where the `apis` object is already available. Use the API documentation below to complete the task. Do not ask the user questions. When done, call apis.supervisor.complete_task(...).

Available app descriptions:
{json.dumps(world.task.app_descriptions, ensure_ascii=False)}

API documentation:
{docs}

Long-term memory (authoritative; use this exact value, do not guess):
{memory}

Task:
{world.task.instruction}

Authentication snippet (copy it into your code and use the returned token):
```python
profile = apis.supervisor.show_profile()
passwords = apis.supervisor.show_account_passwords()
phone_password = [p["password"] for p in passwords if p["account_name"] == "phone"][0]
token = apis.phone.login(username=profile["phone_number"], password=phone_password)["access_token"]
```
Use `token` as the `access_token` argument for every phone API. Do the login in the same code block as the phone calls; do not reuse a token across separate executions.

Implementation hint: `apis.phone.show_alarms(access_token=token)` returns a Python list of alarm dictionaries. Do not use `alarms["data"]`; use `alarms` directly. The alarm identifier field is `alarm_id`.

Write only Python code in a ```python code block. Use `apis` directly. Do not invent API names: use only APIs present in the documentation above. You must finish with apis.supervisor.complete_task()."""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server-url", default="http://127.0.0.1:8001")
    parser.add_argument("--out", default="runs/EXP-27-APPWORLD-PILOT")
    parser.add_argument("--task-id", default="31dc501_2")
    parser.add_argument("--conditions", default="clean,no_memory,wrong")
    parser.add_argument("--max-steps", type=int, default=6)
    args = parser.parse_args()

    if not os.environ.get("APPWORLD_ROOT"):

        raise SystemExit("APPWORLD_ROOT must point to the AppWorld checkout")
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    records = []
    for condition in [x.strip() for x in args.conditions.split(",") if x.strip()]:
        memory = _memory_text(condition)
        instruction = "Set my weekend wake up alarm snooze to the number of minutes in long-term memory."
        with AppWorld(task_id=args.task_id, experiment_name="acl_pilot") as world:
            world.task.instruction = instruction
            token = _phone_token(world)
            task_instruction = "Set my weekend wake up alarm snooze to the number of minutes in long-term memory."
            if memory:
                task_instruction += " Long-term memory: " + memory
            world.task.instruction = task_instruction
            messages = [{"role": "system", "content": _system_prompt(world, memory, token)}, {"role": "user", "content": "Proceed."}]
            trace = []
            success = False
            error = ""
            try:
                for step in range(args.max_steps):
                    response = requests.post(
                        f"{args.server_url.rstrip('/')}/generate",
                        json={"messages": messages, "max_new_tokens": 700, "temperature": 0.0},
                        timeout=300,
                    )
                    response.raise_for_status()
                    text = str(response.json().get("text", ""))
                    code = _extract_code(text)
                    trace.append({"step": step, "model": text[:2000], "code": code[:2000]})
                    if not code:
                        break
                    output = world.execute(code)
                    trace.append({"step": step, "output": str(output)[:3000]})
                    messages.append({"role": "assistant", "content": text})
                    messages.append({"role": "user", "content": "Execution output:\n" + str(output)[:6000] + "\n\nIf not complete, continue with code; otherwise ensure complete_task was called."})
                    if "complete_task" in code and not str(output).startswith("Execution failed"):
                        break
                success = bool(world.evaluate().success)
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                trace.append({"error": error, "traceback": traceback.format_exc()})
            records.append({"condition": condition, "task_id": args.task_id, "success": success, "error": error, "trace": trace})
            print(json.dumps({"condition": condition, "success": success, "error": error}, ensure_ascii=False), flush=True)
    (out / "appworld_pilot.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
