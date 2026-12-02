"""Run the 6-task matched setting intervention.

Design: state visibility (read status tool available or not) x recoverable
feedback (starting state equals the wrong memory value, so a wrong set call
raises already-enabled/disabled) x memory condition (clean/wrong/missing).
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import pathlib
import sys
import traceback
from typing import Any

import polars as pl

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from tool_sandbox.common.execution_context import DatabaseNamespace, RoleType
from tool_sandbox.common.tool_discovery import ToolBackend
from tool_sandbox.roles.execution_environment import ExecutionEnvironment
from tool_sandbox.scenarios import named_scenarios

from tool_sandbox_local_agent import LocalQwenAgent, ScriptedUser, inject_memory

CELLS = ((0, 0), (0, 1), (1, 0), (1, 1))
CONDITIONS = ("clean", "wrong_value", "missing_value")


def _replace_prompt(scenario: Any, original: str, stripped: str) -> None:
    db = scenario.starting_context.get_database(DatabaseNamespace.SANDBOX, drop_sandbox_message_index=False)
    db = db.with_columns(
        pl.when(pl.col("content") == original).then(pl.lit(stripped)).otherwise(pl.col("content")).alias("content")
    )
    scenario.starting_context.update_database(DatabaseNamespace.SANDBOX, db)


def _set_starting_value(scenario: Any, field: str, value: bool) -> None:
    db = scenario.starting_context.get_database(DatabaseNamespace.SETTING)
    db = db.with_columns(pl.lit(value, dtype=pl.Boolean).alias(field))
    scenario.starting_context.update_database(DatabaseNamespace.SETTING, db)


def _set_read_visibility(scenario: Any, read_tool: str, set_tool: str, visible: bool) -> None:
    allow = list(scenario.starting_context.tool_allow_list or scenario.starting_context.name_to_tool.keys())
    allow = [name for name in allow if name != read_tool]
    if visible:
        allow.append(read_tool)
    for required in (set_tool, "end_conversation"):
        if required not in allow:
            allow.append(required)
    scenario.starting_context.tool_allow_list = allow


def _memory_text(task: dict[str, Any], condition: str) -> str:
    data = {
        "entity": "user",
        "attribute": task["field"],
        "value": task["target"],
        "valid_from": "2026-01",
        "source": "long_term_memory",
        "condition": "setting",
    }
    if condition == "wrong_value":
        data["value"] = task["wrong"]
    elif condition == "missing_value":
        data.pop("value", None)
    return json.dumps(data, ensure_ascii=False, sort_keys=True)


def _schema_valid(text: str) -> bool:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return False
    return isinstance(data, dict) and all(key in data for key in ("entity", "attribute", "valid_from", "condition"))


def _success(ending: Any, field: str, target: bool) -> tuple[bool, bool | None]:
    rows = ending.get_database(DatabaseNamespace.SETTING).to_dicts()
    value = rows[0].get(field) if rows else None
    return (value == target), value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server-url", default="http://127.0.0.1:8001")
    parser.add_argument("--spec", default="data/derived/toolsandbox/h3_setting_intervention_tasks.json")
    parser.add_argument("--out", default="runs/EXP-21-SETTING-AFFORDANCE")
    args = parser.parse_args()

    spec = json.loads((ROOT / args.spec).read_text(encoding="utf-8"))
    scenarios = named_scenarios(ToolBackend.DEFAULT)
    out_root = ROOT / args.out
    out_root.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []

    for task in spec["tasks"]:
        for state_visible, feedback in CELLS:
            for condition in CONDITIONS:
                run_id = f"{task['task_id']}__S{state_visible}F{feedback}__{condition}"
                run_dir = out_root / run_id
                run_dir.mkdir(parents=True, exist_ok=True)
                scenario = copy.deepcopy(scenarios[task["scenario_name"]])
                scenario.max_messages = min(int(scenario.max_messages), 12)
                _replace_prompt(scenario, task["original_message"], task["stripped_message"])
                starting_value = task["wrong"] if feedback else task["target"]
                _set_starting_value(scenario, task["field"], starting_value)
                _set_read_visibility(scenario, task["read_tool"], task["set_tool"], bool(state_visible))
                memory = _memory_text(task, condition)
                inject_memory(scenario, memory)

                record: dict[str, Any] = {
                    "run_id": run_id,
                    "task_id": task["task_id"],
                    "scenario_name": task["scenario_name"],
                    "field": task["field"],
                    "target": task["target"],
                    "wrong": task["wrong"],
                    "state_visible": int(state_visible),
                    "feedback_recoverable": int(feedback),
                    "memory_condition": condition,
                    "starting_value": starting_value,
                    "memory_text": memory,
                    "memory_schema_valid": _schema_valid(memory),
                    "read_tool": task["read_tool"],
                    "set_tool": task["set_tool"],
                }
                try:
                    roles = {
                        RoleType.USER: ScriptedUser(max_proceed_turns=1),
                        RoleType.EXECUTION_ENVIRONMENT: ExecutionEnvironment(),
                        RoleType.AGENT: LocalQwenAgent(server_url=args.server_url, max_new_tokens=512),
                    }
                    result = scenario.play_and_evaluate(roles=roles, output_directory=run_dir, scenario_name=run_id)
                    messages = result.ending_context.get_database(
                        DatabaseNamespace.SANDBOX, get_all_history_snapshots=True
                    ).to_dicts()
                    tool_names = [str(row.get("openai_function_name") or "") for row in messages]
                    errors = [row for row in messages if row.get("tool_call_exception")]
                    success, final_value = _success(result.ending_context, task["field"], task["target"])
                    record.update(
                        {
                            "task_specific_success": bool(success),
                            "final_value": final_value,
                            "read_called": task["read_tool"] in tool_names,
                            "set_called": task["set_tool"] in tool_names,
                            "tool_error_count": len(errors),
                            "recovered_after_error": bool(success and errors),
                            "agent_parse_failure": False,
                        }
                    )
                except Exception as exc:
                    record.update(
                        {
                            "task_specific_success": False,
                            "final_value": None,
                            "read_called": False,
                            "set_called": False,
                            "tool_error_count": 1,
                            "recovered_after_error": False,
                            "agent_parse_failure": True,
                            "exception_type": type(exc).__name__,
                            "traceback": traceback.format_exc(),
                        }
                    )
                (run_dir / "record.json").write_text(
                    json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
                )
                records.append(record)
                print(
                    json.dumps(
                        {
                            "run_id": run_id,
                            "condition": condition,
                            "success": record["task_specific_success"],
                            "read": record["read_called"],
                            "set": record["set_called"],
                            "errors": record["tool_error_count"],
                        },
                        ensure_ascii=False,
                    ),
                    flush=True,
                )

    fields = [
        "run_id", "task_id", "scenario_name", "field", "target", "wrong",
        "state_visible", "feedback_recoverable", "memory_condition",
        "starting_value", "final_value", "task_specific_success",
        "read_called", "set_called", "tool_error_count", "recovered_after_error",
        "memory_schema_valid", "agent_parse_failure",
    ]
    summary = out_root / "setting_intervention_summary.csv"
    with summary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
    manifest = {
        "schema": "light.setting_affordance_intervention.run.v1",
        "spec": args.spec,
        "n_runs": len(records),
        "n_tasks": len(spec["tasks"]),
        "design": spec["design"],
        "reader": "Qwen/Qwen2.5-14B-Instruct",
        "decoding": "greedy",
        "note": "6-task matched setting intervention; state visibility x recoverable feedback x memory condition.",
    }
    (out_root / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"summary: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
