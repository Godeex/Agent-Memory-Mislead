"""Build the 12-task feedback-utilization spec (all setting tasks)."""

from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = {
    "wifi": ("get_wifi_status", "set_wifi_status"),
    "cellular": ("get_cellular_service_status", "set_cellular_service_status"),
    "low_battery_mode": ("get_low_battery_mode_status", "set_low_battery_mode_status"),
}


def main() -> int:
    tasks = json.loads((ROOT / "data/derived/toolsandbox/h3_tasks_v3.json").read_text(encoding="utf-8"))["tasks"]
    setting = [task for task in tasks if task["task_type"] == "setting"]
    out = []
    for task in setting:
        field = task["target"]["field"]
        read_tool, set_tool = TOOLS[field]
        target = bool(task["target"]["value"])
        out.append(
            {
                "task_id": task["task_id"],
                "scenario_name": task["scenario_name"],
                "field": field,
                "target": target,
                "wrong": not target,
                "read_tool": read_tool,
                "set_tool": set_tool,
                "original_message": task["original_message"],
                "stripped_message": task["stripped_message"],
            }
        )
    payload = {
        "schema": "light.feedback_utilization.v1",
        "n_tasks": len(out),
        "conditions": ["A_no_feedback", "B_passive_feedback", "C_explicit_state", "D_mandatory_verification"],
        "memory_conditions": ["clean", "wrong_value"],
        "initial_state": "target",
        "tasks": out,
    }
    path = ROOT / "data/derived/toolsandbox/h3_feedback_utilization_tasks.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path} ({len(out)} tasks)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
