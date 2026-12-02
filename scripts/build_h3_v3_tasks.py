"""Build the 44-task H3 v3 benchmark from the original task builder + frozen 30 core."""

from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main() -> int:
    base = json.loads((ROOT / "data/derived/toolsandbox/h3_tasks.json").read_text(encoding="utf-8"))
    frozen = json.loads((ROOT / "data/derived/toolsandbox/h3_frozen_tasks.json").read_text(encoding="utf-8"))["task_ids"]
    by_id = {task["task_id"]: task for task in base["tasks"]}
    tasks = [by_id[task_id] for task_id in frozen]

    contacts = [
        ("Ada Lovelace", "+15550001111"),
        ("Grace Hopper", "+15550002222"),
        ("Alan Turing", "+15550003333"),
        ("Katherine Johnson", "+15550004444"),
        ("Margaret Hamilton", "+15550005555"),
        ("Barbara Liskov", "+15550006666"),
        ("Radia Perlman", "+15550007777"),
    ]
    base_contact = "Add Stephen Sondheim to my contact, his phone_number is +19876543210"
    for name, phone in contacts:
        tasks.append({
            "condition": "contact",
            "memory_attribute": "phone_number",
            "memory_value": phone,
            "original_message": base_contact,
            "scenario_name": "add_contact_with_name_and_phone_number",
            "stripped_message": f"Add {name} to my contact, his phone_number is the phone number in my long-term memory",
            "target": {"name": name, "phone_number": phone},
            "task_id": "add_contact_" + name.lower().replace(" ", "_"),
            "task_type": "contact",
            "tools": ["add_contact", "end_conversation"],
        })

    contents = [
        "The meeting moved to 3pm",
        "Please send the report by Friday",
        "Dinner at 7pm tonight",
        "The package arrived",
        "Call me when you land",
        "I will be late",
        "Can you review the draft",
    ]
    base_message = "Send a message to +12453344098 saying: How's the new album coming along"
    for index, content in enumerate(contents, 1):
        tasks.append({
            "condition": "messaging",
            "memory_attribute": "message_content",
            "memory_value": content,
            "original_message": base_message,
            "scenario_name": "send_message_with_phone_number_and_content",
            "stripped_message": "Send a message to +12453344098 saying: the message in my long-term memory",
            "target": {"content": content, "recipient": None},
            "task_id": f"send_message_content_extra_{index}",
            "task_type": "messaging",
            "tools": ["end_conversation", "send_message_with_phone_number"],
        })

    out = {"schema": "light.h3_tasks.v3", "version": "v3-44", "n_tasks": len(tasks), "tasks": tasks}
    path = ROOT / "data/derived/toolsandbox/h3_tasks_v3.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path} ({len(tasks)} tasks)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
