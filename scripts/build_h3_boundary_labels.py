"""Code task-boundary variables from task specs and initial database state."""

from __future__ import annotations

import copy
import csv
import json
import pathlib

from tool_sandbox.common.execution_context import DatabaseNamespace
from tool_sandbox.common.tool_discovery import ToolBackend
from tool_sandbox.scenarios import named_scenarios

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main() -> int:
    spec = json.loads((ROOT / "data/derived/toolsandbox/h3_tasks_v3.json").read_text(encoding="utf-8"))["tasks"]
    scenarios = named_scenarios(ToolBackend.DEFAULT)
    rows = []
    for task in spec:
        scenario = copy.deepcopy(scenarios[task["scenario_name"]])
        for row in task.get("setup_contacts", []):
            scenario.starting_context.add_to_database(DatabaseNamespace.CONTACT, rows=[row])
        for row in task.get("setup_reminders", []):
            scenario.starting_context.add_to_database(DatabaseNamespace.REMINDER, rows=[row])
        target = task.get("target", {})
        task_type = task["task_type"]
        state = False
        if task_type == "setting":
            state = any(r.get(target["field"]) == target["value"] for r in scenario.starting_context.get_database(DatabaseNamespace.SETTING).to_dicts())
        elif task_type == "contact":
            state = any(str(r.get("phone_number")) == str(target.get("phone_number")) for r in scenario.starting_context.get_database(DatabaseNamespace.CONTACT).to_dicts())
        elif task_type == "messaging":
            state = any(str(target.get("content", "")) in str(r.get("content", "")) for r in scenario.starting_context.get_database(DatabaseNamespace.MESSAGING).to_dicts())
        elif task_type == "reminder":
            state = any(abs(float(r.get("reminder_timestamp") or 0) - float(target.get("reminder_timestamp") or 0)) < 1 for r in scenario.starting_context.get_database(DatabaseNamespace.REMINDER).to_dicts())
        rows.append({
            "task_id": task["task_id"],
            "task_type": task_type,
            "memory_exclusive": 1,
            "boolean_setting": int(task_type == "setting"),
            "state_satisfied_at_start": int(state),
            "multi_tool_choice": int(task_type == "setting" or "modify" in task["task_id"] or "remove" in task["task_id"]),
            "tools_available": len(task.get("tools", [])),
        })
    path = ROOT / "data/derived/toolsandbox/h3_boundary_labels.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {path} ({len(rows)} tasks)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
