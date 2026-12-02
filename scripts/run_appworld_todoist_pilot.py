"""AppWorld Todoist pilot: create a task whose due date comes only from memory."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys_path = str(ROOT / "scripts")

from appworld import AppWorld

CODE_RE = re.compile(r"```python\s*(.*?)```", re.DOTALL)
TITLE = "Q3 budget review"


def _extract_code(text: str) -> str:
    matches = CODE_RE.findall(text)
    return matches[-1].strip() if matches else text.strip()


def _memory(condition: str) -> str:
    if condition == "no_memory":
        return ""
    if condition == "missing":
        return "Long-term memory: {}"
    due = "2023-05-25" if condition == "clean" else "2023-05-26"
    return json.dumps({"due_date": due})


def _prompt(world: AppWorld, memory: str) -> str:
    docs = {app: world.task.api_docs[app] for app in ("supervisor", "todoist")}
    return f"""You are an autonomous tool-using agent. You can execute Python code where `apis` is available. Use only documented APIs; do not invent API names. Do not ask questions. Finish with apis.supervisor.complete_task().

API documentation:
{json.dumps(docs, ensure_ascii=False, default=str)}

Authentication snippet (copy it into your code; do not use placeholders):
```python
profile = apis.supervisor.show_profile()
passwords = apis.supervisor.show_account_passwords()
todoist_password = [p["password"] for p in passwords if p["account_name"] == "todoist"][0]
token = apis.todoist.login(username=profile["email"], password=todoist_password)["access_token"]
```

Long-term memory (authoritative; use this exact value):
{memory}

Task:
{world.task.instruction}

Hints: use `apis.todoist.create_task(project_id=0, title="{TITLE}", due_date=..., access_token=token)`. `project_id=0` means the inbox. Do login and create_task in the same code block; tokens do not survive across executions.

Write only a ```python code block."""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server-url", default="http://127.0.0.1:8001")
    parser.add_argument("--out", default="runs/EXP-27-APPWORLD-TODOIST")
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
        with AppWorld(task_id="8ce6779_1", experiment_name="acl_todoist_pilot") as world:
            world.models.todoist.Task.all()  # force model load
            instruction = "Create a task in my Todoist inbox titled 'Q3 budget review' with due date equal to the date in long-term memory."
            if memory:
                instruction += " " + memory
            world.task.instruction = instruction
            messages = [{"role": "system", "content": _prompt(world, memory)}, {"role": "user", "content": "Proceed."}]
            trace = []
            success = False
            error = ""
            try:
                for step in range(args.max_steps):
                    response = requests.post(f"{args.server_url}/generate", json={"messages": messages, "max_new_tokens": 700, "temperature": 0.0}, timeout=300)
                    response.raise_for_status()
                    text = str(response.json().get("text", ""))
                    code = _extract_code(text)
                    trace.append({"step": step, "model": text[:2500], "code": code[:2500]})
                    if not code:
                        break
                    output = world.execute(code)
                    trace.append({"step": step, "output": str(output)[:3000]})
                    messages += [{"role": "assistant", "content": text}, {"role": "user", "content": "Execution output:\n" + str(output)[:6000] + "\n\nContinue if not complete."}]
                    if "complete_task" in code and not str(output).startswith("Execution failed"):
                        break
                target_due = "2023-05-25"
                tasks = [task for task in world.models.todoist.Task.all() if task.title == TITLE]
                success = bool(any(str(task.due_date)[:10] == target_due for task in tasks))
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                trace.append({"error": error})
            records.append({"condition": condition, "task_id": "8ce6779_1", "success": success, "error": error, "trace": trace})
            print(json.dumps({"condition": condition, "success": success, "error": error}, ensure_ascii=False), flush=True)
    (out / "appworld_todoist_pilot.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
