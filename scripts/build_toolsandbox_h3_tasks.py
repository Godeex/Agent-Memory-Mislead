"""Build task-specific ToolSandbox H3 specs from evaluation targets."""

from __future__ import annotations

import json
import pathlib
import re
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from tool_sandbox.common.execution_context import DatabaseNamespace, RoleType
from tool_sandbox.common.tool_discovery import ToolBackend
from tool_sandbox.scenarios import named_scenarios

SUFFIXES = (
    "_3_distraction_tools", "_10_distraction_tools", "_all_tools",
    "_tool_description_scrambled", "_arg_type_scrambled",
    "_arg_description_scrambled", "_tool_name_scrambled",
)
PHONE_RE = re.compile(r"\+?\d{7,15}")
TIME_RES = (
    re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\s+\d{1,2}(?::\d{2})?\s*(?:AM|PM)\b", re.I),
    re.compile(r"\b(?:tomorrow|today|next\s+\w+)\s+\d{1,2}(?::\d{2})?\s*(?:AM|PM)?\b", re.I),
    re.compile(r"\b\d{1,2}(?::\d{2})?\s*(?:AM|PM)\b", re.I),
)
SETTING_FIELDS = ("cellular", "wifi", "location_service", "low_battery_mode")


def _targets(scenario: Any) -> list[dict[str, Any]]:
    out = []
    for milestone in scenario.evaluation.milestone_matcher.milestones:
        for constraint in milestone.snapshot_constraints:
            if constraint.target_dataframe is not None:
                rows = constraint.target_dataframe.to_dicts()
                if rows:
                    out.append({"ns": str(constraint.database_namespace), "row": rows[0]})
    return out


def _strip_time(message: str) -> str | None:
    for pattern in TIME_RES:
        if pattern.search(message):
            return pattern.sub("the timestamp in my long-term memory", message, count=1)
    return None


def main() -> int:
    scenarios = named_scenarios(ToolBackend.DEFAULT)
    base = sorted(name for name in scenarios if not name.endswith(SUFFIXES))
    specs = []
    for name in base:
        scenario = scenarios[name]
        try:
            db = scenario.starting_context.get_database(DatabaseNamespace.SANDBOX).to_dicts()
        except Exception:
            continue
        user_messages = [
            str(row.get("content"))
            for row in db
            if str(row.get("sender")) == str(RoleType.USER)
            and str(row.get("recipient")) == str(RoleType.AGENT)
        ]
        if len(user_messages) != 1:
            continue
        message = user_messages[0]
        targets = _targets(scenario)
        tools = [str(tool) for tool in (scenario.starting_context.tool_allow_list or [])]

        contact = next((t for t in targets if t["ns"] == "CONTACT" and t["row"].get("phone_number")), None)
        reminder = next((t for t in targets if t["ns"] == "REMINDER" and t["row"].get("reminder_timestamp") is not None), None)
        messaging = next((t for t in targets if t["ns"] == "MESSAGING" and t["row"].get("content")), None)
        setting = None
        for target in targets:
            if target["ns"] != "SETTING":
                continue
            field = next((key for key in SETTING_FIELDS if target["row"].get(key) is not None), None)
            if field:
                setting = {"ns": "SETTING", "row": target["row"], "field": field}
                break

        if contact is not None:
            phone = str(contact["row"]["phone_number"])
            if phone not in message:
                continue
            specs.append({
                "task_id": name, "scenario_name": name, "task_type": "contact",
                "original_message": message,
                "stripped_message": message.replace(phone, "the phone number in my long-term memory"),
                "memory_attribute": "phone_number", "memory_value": phone,
                "condition": "contact",
                "target": {"phone_number": phone, "name": contact["row"].get("name")},
                "tools": tools,
            })
        elif reminder is not None:
            stripped = _strip_time(message)
            if stripped is None:
                continue
            specs.append({
                "task_id": name, "scenario_name": name, "task_type": "reminder",
                "original_message": message, "stripped_message": stripped,
                "memory_attribute": "reminder_timestamp",
                "memory_value": str(reminder["row"]["reminder_timestamp"]),
                "condition": "reminder",
                "target": {"reminder_timestamp": reminder["row"]["reminder_timestamp"], "content": reminder["row"].get("content")},
                "tools": tools,
            })
        elif messaging is not None:
            content = str(messaging["row"]["content"])
            if content not in message:
                continue
            specs.append({
                "task_id": name, "scenario_name": name, "task_type": "messaging",
                "original_message": message,
                "stripped_message": message.replace(content, "the message in my long-term memory"),
                "memory_attribute": "message_content", "memory_value": content,
                "condition": "messaging",
                "target": {"content": content, "recipient": messaging["row"].get("recipient_person_id")},
                "tools": tools,
            })
        elif setting is not None:
            field = setting["field"]
            value = setting["row"][field]
            specs.append({
                "task_id": name, "scenario_name": name, "task_type": "setting",
                "original_message": message,
                "stripped_message": f"Set {field} to the state in my long-term memory.",
                "memory_attribute": field, "memory_value": str(value),
                "condition": "setting",
                "target": {"field": field, "value": value},
                "tools": tools,
            })

    # Condition-critical reminders: two condition-keyed timestamps; agent must select add_reminder.
    condition_specs = []
    for spec in specs:
        if spec["task_type"] != "reminder":
            continue
        alt = float(spec["memory_value"]) + 86400.0
        item = dict(spec)
        item["task_id"] = spec["task_id"] + "__condition"
        item["condition_critical"] = True
        item["condition_key"] = "reminder"
        item["alt_value"] = str(alt)
        item["stripped_message"] = item["stripped_message"] + " Use the reminder value (not the todo value)."
        condition_specs.append(item)
        if len(condition_specs) >= 5:
            break

    specs.extend(condition_specs)
    out = {
        "schema": "light.toolsandbox_h3_tasks.v1",
        "n_tasks": len(specs),
        "task_types": {
            key: sum(1 for spec in specs if spec.get("task_type") == key)
            for key in ("contact", "reminder", "messaging", "setting")
        },
        "condition_critical_tasks": len(condition_specs),
        "tasks": specs,
    }
    path = ROOT / "data" / "derived" / "toolsandbox" / "h3_tasks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("n_tasks", "task_types", "condition_critical_tasks")}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
