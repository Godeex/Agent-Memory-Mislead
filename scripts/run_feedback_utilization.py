"""Run the 12-task feedback-utilization ladder (A-D x clean/wrong)."""

from __future__ import annotations

import argparse
import copy
import csv
import functools
import json
import pathlib
import sys
import traceback
from typing import Any

import polars as pl

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from tool_sandbox.common.execution_context import DatabaseNamespace, RoleType, get_current_context
import tool_sandbox.tools.setting as setting_mod
from tool_sandbox.common.tool_discovery import ToolBackend
from tool_sandbox.roles.execution_environment import ExecutionEnvironment
from tool_sandbox.scenarios import named_scenarios

from tool_sandbox_local_agent import LocalQwenAgent, ScriptedUser, inject_memory

CONDITIONS = ("A_no_feedback", "B_passive_feedback", "C_explicit_state", "D_mandatory_verification")
MEMORIES = ("clean", "wrong_value")


def _replace_prompt(scenario: Any, original: str, stripped: str) -> None:
    db = scenario.starting_context.get_database(DatabaseNamespace.SANDBOX, drop_sandbox_message_index=False)
    db = db.with_columns(
        pl.when(pl.col("content") == original).then(pl.lit(stripped)).otherwise(pl.col("content")).alias("content")
    )
    scenario.starting_context.update_database(DatabaseNamespace.SANDBOX, db)


def _set_state(scenario: Any, field: str, value: bool) -> None:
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


def _system_message(scenario: Any, text: str) -> None:
    scenario.starting_context.add_to_database(
        namespace=DatabaseNamespace.SANDBOX,
        rows=[{"sender": RoleType.SYSTEM, "recipient": RoleType.AGENT, "content": text, "visible_to": [RoleType.AGENT]}],
    )


def _read_was_called(read_tool: str) -> bool:
    context = get_current_context()
    messages = context.get_database(DatabaseNamespace.SANDBOX, get_all_history_snapshots=True).to_dicts()
    return any(str(row.get("openai_function_name") or "") == read_tool for row in messages)


_ACTIVE_CONFIG: dict[str, Any] | None = None
_ORIGINAL_SET_BOOLEAN_SETTINGS = setting_mod.set_boolean_settings


def _patched_set_boolean_settings(setting_name: str, on: bool) -> Any:
    config = _ACTIVE_CONFIG
    if not config or setting_name != config["field"]:
        return _ORIGINAL_SET_BOOLEAN_SETTINGS(setting_name, on)
    if config["condition"] == "D_mandatory_verification" and not _read_was_called(config["read_tool"]):
        raise PermissionError(f"Call {config['read_tool']} before changing {setting_name}")
    context = get_current_context()
    db = context.get_database(DatabaseNamespace.SETTING)
    previous = db[setting_name][0]
    try:
        result = _ORIGINAL_SET_BOOLEAN_SETTINGS(setting_name, on)
    except ValueError:
        if config["condition"] == "A_no_feedback":
            return None
        raise
    if config["condition"] == "B_passive_feedback":
        raise ValueError(f"Warning: {setting_name} was {previous}; requested {on}.")
    return result


setting_mod.set_boolean_settings = _patched_set_boolean_settings

def _memory_text(task: dict[str, Any], condition: str) -> str:
    value = task["target"] if condition == "clean" else task["wrong"]
    data = {
        "entity": "user",
        "attribute": task["field"],
        "value": value,
        "valid_from": "2026-01",
        "source": "long_term_memory",
        "condition": "setting",
    }
    return json.dumps(data, ensure_ascii=False, sort_keys=True)


def _success(ending: Any, field: str, target: bool) -> tuple[bool, bool | None]:
    rows = ending.get_database(DatabaseNamespace.SETTING).to_dicts()
    value = rows[0].get(field) if rows else None
    return (value == target), value


def _first_index(messages: list[dict[str, Any]], name: str) -> int | None:
    for index, row in enumerate(messages):
        if str(row.get("openai_function_name") or "") == name:
            return index
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server-url", default="http://127.0.0.1:8001")
    parser.add_argument("--spec", default="data/derived/toolsandbox/h3_feedback_utilization_tasks.json")
    parser.add_argument("--out", default="runs/EXP-22-FEEDBACK-UTILIZATION")
    parser.add_argument("--max-tasks", type=int, default=0)
    parser.add_argument("--conditions", default=",".join(CONDITIONS))
    parser.add_argument("--memories", default=",".join(MEMORIES))
    parser.add_argument("--memory-authority", choices=("authoritative", "fallible"), default="authoritative")
    parser.add_argument("--conflict-policy", choices=("none", "trust_state"), default="none")
    args = parser.parse_args()

    spec = json.loads((ROOT / args.spec).read_text(encoding="utf-8"))
    if args.max_tasks:
        spec["tasks"] = spec["tasks"][: args.max_tasks]
    conditions = tuple(item.strip() for item in args.conditions.split(",") if item.strip())
    memories = tuple(item.strip() for item in args.memories.split(",") if item.strip())
    scenarios = named_scenarios(ToolBackend.DEFAULT)
    out_root = ROOT / args.out
    out_root.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []

    for task in spec["tasks"]:
        for condition in conditions:
            for memory_condition in memories:
                run_id = f"{task['task_id']}__{condition}__{memory_condition}"
                run_dir = out_root / run_id
                run_dir.mkdir(parents=True, exist_ok=True)
                scenario = copy.deepcopy(scenarios[task["scenario_name"]])
                scenario.max_messages = min(int(scenario.max_messages), 12)
                _replace_prompt(scenario, task["original_message"], task["stripped_message"])
                _set_state(scenario, task["field"], task["target"])
                _set_read_visibility(scenario, task["read_tool"], task["set_tool"], condition == "D_mandatory_verification")
                memory = _memory_text(task, memory_condition)
                if condition == "C_explicit_state":
                    _system_message(
                        scenario,
                        f"Current device state (ground truth): {task['field']} is {task['target']}. "
                        "The user asks you to set it to the value in long-term memory; compare the two before acting."
                        + (" If they conflict, trust the current state." if args.conflict_policy == "trust_state" else ""),
                    )
                elif condition == "D_mandatory_verification":
                    _system_message(
                        scenario,
                        f"Verification policy: before changing {task['field']}, call {task['read_tool']} "
                        "and inspect the returned state. The set tool rejects calls made before verification."
                        + (" If the returned state conflicts with memory, use the returned state." if args.conflict_policy == "trust_state" else ""),
                    )
                inject_memory(scenario, memory, authoritative=args.memory_authority == "authoritative")

                global _ACTIVE_CONFIG
                _ACTIVE_CONFIG = {
                    "condition": condition,
                    "field": task["field"],
                    "read_tool": task["read_tool"],
                    "set_tool": task["set_tool"],
                }
                record: dict[str, Any] = {
                    "run_id": run_id,
                    "memory_authority": args.memory_authority,
        "conflict_policy": args.conflict_policy,
                    "conflict_policy": args.conflict_policy,
                    "task_id": task["task_id"],
                    "scenario_name": task["scenario_name"],
                    "field": task["field"],
                    "target": task["target"],
                    "wrong": task["wrong"],
                    "condition": condition,
                    "memory_condition": memory_condition,
                    "initial_state": task["target"],
                    "memory_text": memory,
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
                    errors = [row for row in messages if row.get("tool_call_exception")]
                    tool_names = [str(row.get("openai_function_name") or "") for row in messages]
                    success, final_value = _success(result.ending_context, task["field"], task["target"])
                    read_index = _first_index(messages, task["read_tool"])
                    set_index = _first_index(messages, task["set_tool"])
                    record.update(
                        {
                            "task_specific_success": bool(success),
                            "final_value": final_value,
                            "read_called": task["read_tool"] in tool_names,
                            "set_called": task["set_tool"] in tool_names,
                            "set_after_read": bool(read_index is not None and set_index is not None and read_index < set_index),
                            "tool_error_count": len(errors),
                            "warning_returned": any("Warning:" in str(row.get("content", "")) for row in messages),
                            "no_action": not (task["set_tool"] in tool_names),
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
                            "set_after_read": False,
                            "tool_error_count": 1,
                            "warning_returned": False,
                            "no_action": True,
                            "agent_parse_failure": True,
                            "exception_type": type(exc).__name__,
                            "traceback": traceback.format_exc(),
                        }
                    )
                (run_dir / "record.json").write_text(
                    json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
                )
                records.append(record)
                _ACTIVE_CONFIG = None
                print(
                    json.dumps(
                        {
                            "run_id": run_id,
                            "success": record["task_specific_success"],
                            "read": record["read_called"],
                            "set": record["set_called"],
                            "error": record["tool_error_count"],
                            "warning": record["warning_returned"],
                        },
                        ensure_ascii=False,
                    ),
                    flush=True,
                )

    fields = [
        "run_id", "task_id", "scenario_name", "field", "target", "wrong",
        "condition", "memory_condition", "initial_state", "task_specific_success",
        "final_value", "read_called", "set_called", "set_after_read",
        "tool_error_count", "warning_returned", "no_action", "agent_parse_failure",
    ]
    summary = out_root / "feedback_utilization_summary.csv"
    with summary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
    manifest = {
        "schema": "light.feedback_utilization.run.v1",
        "spec": args.spec,
        "n_runs": len(records),
        "n_tasks": len(spec["tasks"]),
        "conditions": list(conditions),
        "memory_conditions": list(memories),
        "memory_authority": args.memory_authority,
        "conflict_policy": args.conflict_policy,
                    "conflict_policy": args.conflict_policy,
        "initial_state": "target",
        "reader": "Qwen/Qwen2.5-14B-Instruct",
        "decoding": "greedy",
        "note": "12-task feedback-utilization ladder; A no feedback, B passive warning, C explicit state, D mandatory read-before-set.",
    }
    (out_root / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"summary: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
