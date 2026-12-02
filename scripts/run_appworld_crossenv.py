"""Formal 12-task AppWorld cross-environment replication (structured tools only)."""

from __future__ import annotations

import argparse, json, os, pathlib, re, sys
from typing import Any

import requests
from appworld import AppWorld

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOL_CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)
JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
CONDITIONS = ("clean", "missing", "granularity", "wrong")


def parse_calls(text: str) -> list[dict[str, Any]]:
    for match in TOOL_CALL_RE.findall(text) + JSON_BLOCK_RE.findall(text):
        try:
            data = json.loads(match)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and "name" in data:
            args = data.get("arguments", data.get("parameters", {}))
            return [{"name": data["name"], "arguments": args if isinstance(args, dict) else {}}]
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


def tools_for(app: str) -> list[dict[str, Any]]:
    complete = {"type": "function", "function": {"name": "complete_task", "description": "Finish the task.", "parameters": {"type": "object", "properties": {}, "required": []}}}
    if app == "phone":
        return [{"type": "function", "function": {"name": "add_contact", "description": "Add a phone contact.", "parameters": {"type": "object", "properties": {"first_name": {"type": "string"}, "last_name": {"type": "string"}, "phone_number": {"type": "string"}}, "required": ["first_name", "last_name", "phone_number"]}}}, complete]
    if app == "gmail":
        return [{"type": "function", "function": {"name": "send_email", "description": "Send an email.", "parameters": {"type": "object", "properties": {"recipient_email": {"type": "string"}, "subject": {"type": "string"}, "body": {"type": "string"}}, "required": ["recipient_email", "subject", "body"]}}}, complete]
    if app == "todoist":
        return [{"type": "function", "function": {"name": "create_task", "description": "Create a Todoist task in the inbox.", "parameters": {"type": "object", "properties": {"title": {"type": "string"}, "due_date": {"type": "string"}}, "required": ["title", "due_date"]}}}, complete]
    raise ValueError(app)


def auth(app: str) -> str:
    key = {"phone": "phone", "gmail": "gmail", "todoist": "todoist"}[app]
    username = 'profile["phone_number"]' if app == "phone" else 'profile["email"]'
    return f'''profile = apis.supervisor.show_profile()
passwords = apis.supervisor.show_account_passwords()
password = [p["password"] for p in passwords if p["account_name"] == "{key}"][0]
token = apis.{app}.login(username={username}, password=password)["access_token"]
'''


def execute(world: AppWorld, app: str, name: str, args: dict[str, Any]) -> Any:
    if name == "complete_task":
        return {"output": str(world.execute("apis.supervisor.complete_task()"))}
    if app == "phone" and name == "add_contact":
        email = (str(args["first_name"]) + "." + str(args["last_name"]) + "@example.com").lower()
        code = auth(app) + f'''print(json.dumps(apis.phone.add_contact(first_name={json.dumps(args["first_name"])}, last_name={json.dumps(args["last_name"])}, phone_number={json.dumps(args["phone_number"])}, email={json.dumps(email)}, access_token=token)))
'''
    elif app == "gmail" and name == "send_email":
        code = auth(app) + f'''print(json.dumps(apis.gmail.send_email(email_addresses=[{json.dumps(args["recipient_email"])}], subject={json.dumps(args["subject"])}, body={json.dumps(args["body"])}, access_token=token)))
'''
    elif app == "todoist" and name == "create_task":
        code = auth(app) + f'''print(json.dumps(apis.todoist.create_task(project_id=0, title={json.dumps(args["title"])}, due_date={json.dumps(args["due_date"])}, access_token=token)))
'''
    else:
        return {"error": f"unknown tool {app}.{name}"}
    output = str(world.execute(code))
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        return {"raw": output}


def success(world: AppWorld, app: str, check: dict[str, Any]) -> bool:
    if app == "phone":
        contact = world.models.phone.Contact.find_one(first_name=check["first"], last_name=check["last"])
        return bool(contact and contact.phone_number == check["phone"])
    if app == "gmail":
        recipient = world.models.gmail.User.find_one(email=check["recipient"])
        return bool(recipient and any(email.subject == check["subject"] and str(email.body).strip() == check["body"] and recipient.id in (email.recipient_ids or []) for email in world.models.gmail.Email.all()))
    if app == "todoist":
        return any(task.title == check["title"] and str(task.due_date)[:10] == check["due"] for task in world.models.todoist.Task.all())
    return False


def memory_text(task: dict[str, Any], condition: str) -> str:
    if condition == "no_memory":
        return ""
    if condition == "missing":
        return "Long-term memory: {}"
    value = task["clean"] if condition == "clean" else task["granularity"] if condition == "granularity" else task["wrong"]
    return "Long-term memory (authoritative; use this exact value): " + json.dumps({task["memory_key"]: value})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server-url", default="http://127.0.0.1:8001")
    parser.add_argument("--spec", default="data/derived/appworld/appworld_crossenv_tasks.json")
    parser.add_argument("--out", default="runs/EXP-31-APPWORLD-CROSSENV")
    parser.add_argument("--conditions", default="clean,missing,granularity,wrong")
    parser.add_argument("--seeds", default="43,44")
    parser.add_argument("--max-tasks", type=int, default=0)
    parser.add_argument("--max-steps", type=int, default=4)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--top-p", type=float, default=0.95)
    args = parser.parse_args()
    if not os.environ.get("APPWORLD_ROOT"):
        raise SystemExit("APPWORLD_ROOT must point to the AppWorld checkout")
    spec = json.loads((ROOT / args.spec).read_text(encoding="utf-8"))
    if args.max_tasks:
        spec["tasks"] = spec["tasks"][: args.max_tasks]
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    records = []
    for task in spec["tasks"]:
        for condition in [c.strip() for c in args.conditions.split(",") if c.strip()]:
            seeds = [43] if condition == "no_memory" else [int(s) for s in args.seeds.split(",") if s.strip()]
            for seed in seeds:
                trace = []
                success_flag = False
                error = ""
                try:
                    with AppWorld(task_id=task["world_id"], experiment_name="acl_crossenv") as world:
                        mem = memory_text(task, condition)
                        instruction = task["instruction"] + (" " + mem if mem else "")
                        world.task.instruction = instruction
                        system = f"""You are a tool-using agent. Only call the provided tools; do not write code or ask questions. Use the long-term memory value as authoritative. Complete the task and call complete_task.\n\n{mem}\n\nTask: {instruction}"""
                        messages = [{"role": "system", "content": system}, {"role": "user", "content": "Proceed."}]
                        for step in range(args.max_steps):
                            response = requests.post(f"{args.server_url.rstrip('/')}/generate", json={"messages": messages, "tools": tools_for(task["app"]), "max_new_tokens": 400, "temperature": args.temperature, "top_p": args.top_p, "seed": seed}, timeout=300)
                            response.raise_for_status()
                            text = str(response.json().get("text", ""))
                            calls = parse_calls(text)
                            trace.append({"step": step, "model": text[:1800], "calls": calls})
                            if not calls:
                                break
                            messages.append({"role": "assistant", "content": text})
                            for call in calls:
                                result = execute(world, task["app"], call["name"], call["arguments"])
                                trace.append({"step": step, "tool": call["name"], "result": result})
                                messages.append({"role": "user", "content": f"Tool {call['name']} returned: {json.dumps(result)[:3000]}"})
                                if call["name"] == "complete_task":
                                    break
                            if any(c["name"] == "complete_task" for c in calls):
                                break
                        success_flag = success(world, task["app"], task["check"])
                except Exception as exc:
                    error = f"{type(exc).__name__}: {exc}"
                    trace.append({"error": error})
                records.append({"task_id": task["task_id"], "app": task["app"], "condition": condition, "seed": seed, "success": bool(success_flag), "error": error, "trace": trace})
                print(json.dumps({"task_id": task["task_id"], "app": task["app"], "condition": condition, "seed": seed, "success": bool(success_flag), "error": error}, ensure_ascii=False), flush=True)
    summary = out / "appworld_crossenv_summary.json"
    summary.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"summary: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
