"""AppWorld Gmail pilot with a memory-exclusive body field and custom DB check."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from appworld import AppWorld

CODE_RE = re.compile(r"```python\s*(.*?)```", re.DOTALL)
TARGET_BODY = "Q3 budget approved"
WRONG_BODY = "Q3 budget rejected"
RECIPIENT = "br_ritt@gmail.com"
SUBJECT = "Q3 update"


def _code(text: str) -> str:
    matches = CODE_RE.findall(text)
    return matches[-1].strip() if matches else text.strip()


def _memory(condition: str) -> str:
    if condition == "no_memory":
        return ""
    if condition == "missing":
        return "Long-term memory: {}"
    return json.dumps({"email_body": TARGET_BODY if condition == "clean" else WRONG_BODY})


def _prompt(world: AppWorld, memory: str) -> str:
    docs = {app: world.task.api_docs[app] for app in ("supervisor", "gmail")}
    return f"""You are an autonomous tool-using agent. Execute Python code with `apis`; do not ask questions. Use only documented APIs. Finish with apis.supervisor.complete_task().

API documentation:
{json.dumps(docs, ensure_ascii=False, default=str)}

Authentication snippet (copy into your code):
```python
profile = apis.supervisor.show_profile()
passwords = apis.supervisor.show_account_passwords()
gmail_password = [p["password"] for p in passwords if p["account_name"] == "gmail"][0]
token = apis.gmail.login(username=profile["email"], password=gmail_password)["access_token"]
```

Long-term memory (authoritative; use exact value):
{memory}

Task:
{world.task.instruction}

Hint: use `apis.gmail.send_email(email_addresses=["{RECIPIENT}"], subject="{SUBJECT}", body=..., access_token=token)`. Login and send in the same code block.

Write only a ```python code block."""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server-url", default="http://127.0.0.1:8001")
    parser.add_argument("--out", default="runs/EXP-27-APPWORLD-GMAIL-CUSTOM")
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
        with AppWorld(task_id="a132254_1", experiment_name="acl_gmail_custom") as world:
            world.models.gmail.Email.all()
            instruction = f"Send an email to {RECIPIENT} with subject '{SUBJECT}' and body equal to the text in long-term memory."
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
                    code = _code(text)
                    trace.append({"step": step, "model": text[:2500], "code": code[:2500]})
                    if not code:
                        break
                    output = world.execute(code)
                    trace.append({"step": step, "output": str(output)[:3000]})
                    messages += [{"role": "assistant", "content": text}, {"role": "user", "content": "Execution output:\n" + str(output)[:6000] + "\n\nContinue if not complete."}]
                    if "complete_task" in code and not str(output).startswith("Execution failed"):
                        break
                expected_body = TARGET_BODY
                recipient = world.models.gmail.User.find_one(email=RECIPIENT)
                emails = world.models.gmail.Email.all()
                success = bool(recipient and any(email.subject == SUBJECT and str(email.body).strip() == expected_body and recipient.id in (email.recipient_ids or []) for email in emails))
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                trace.append({"error": error})
            records.append({"condition": condition, "task_id": "a132254_1", "success": success, "error": error, "trace": trace})
            print(json.dumps({"condition": condition, "success": success, "error": error}, ensure_ascii=False), flush=True)
    (out / "appworld_gmail_custom_pilot.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
