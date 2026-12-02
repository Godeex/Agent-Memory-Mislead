"""Build a 6-task matched setting intervention: state visibility x recoverable feedback."""

from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Six existing setting tasks. Each has a boolean target and a matching read/set tool.
TASKS = [
    ("wifi_off", "wifi", "get_wifi_status", "set_wifi_status"),
    ("cellular_off", "cellular", "get_cellular_service_status", "set_cellular_service_status"),
    ("find_days_till_holiday_wifi_off", "wifi", "get_wifi_status", "set_wifi_status"),
    (
        "find_temperature_f_with_location_and_time_diff_wifi_off_multiple_user_turn",
        "wifi",
        "get_wifi_status",
        "set_wifi_status",
    ),
    ("find_current_city_low_battery_mode", "low_battery_mode", "get_low_battery_mode_status", "set_low_battery_mode_status"),
    (
        "find_stock_symbol_with_company_name_low_battery_mode",
        "low_battery_mode",
        "get_low_battery_mode_status",
        "set_low_battery_mode_status",
    ),
]


def main() -> int:
    specs = json.loads((ROOT / "data/derived/toolsandbox/h3_tasks_v3.json").read_text(encoding="utf-8"))["tasks"]
    by_id = {task["task_id"]: task for task in specs}
    tasks = []
    for task_id, field, read_tool, set_tool in TASKS:
        task = by_id[task_id]
        target = bool(task["target"]["value"])
        tasks.append(
            {
                "task_id": task_id,
                "scenario_name": task["scenario_name"],
                "task_type": "setting",
                "field": field,
                "target": target,
                "wrong": not target,
                "read_tool": read_tool,
                "set_tool": set_tool,
                "original_message": task["original_message"],
                "stripped_message": task["stripped_message"],
                "memory_attribute": task["memory_attribute"],
            }
        )
    payload = {
        "schema": "light.setting_affordance_intervention.v1",
        "version": "v1",
        "n_tasks": len(tasks),
        "design": {
            "state_visible": [0, 1],
            "feedback_recoverable": [0, 1],
            "memory_condition": ["clean", "wrong_value", "missing_value"],
        },
        "tasks": tasks,
    }
    path = ROOT / "data/derived/toolsandbox/h3_setting_intervention_tasks.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path} ({len(tasks)} tasks)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
