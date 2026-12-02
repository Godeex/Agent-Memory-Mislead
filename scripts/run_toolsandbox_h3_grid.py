"""Run the 30-task × 8-variant task-specific H3 pilot grid."""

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

VARIANTS = (
    "clean",
    "missing_field",
    "missing_time",
    "granularity_mismatch",
    "field_name_drift",
    "format_marker_damage",
    "structural_organization_damage",
    "wrong_value",
)


def _replace_prompt(scenario: Any, original: str, stripped: str) -> None:
    db = scenario.starting_context.get_database(DatabaseNamespace.SANDBOX, drop_sandbox_message_index=False)
    db = db.with_columns(
        pl.when(pl.col("content") == original).then(pl.lit(stripped)).otherwise(pl.col("content")).alias("content")
    )
    scenario.starting_context.update_database(DatabaseNamespace.SANDBOX, db)


def _schema_valid(text: str) -> bool:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return False
    if isinstance(data, dict) and "data" in data and isinstance(data["data"], dict):
        data = data["data"]
    if isinstance(data, dict) and "conditions" in data:
        return all(isinstance(item, dict) and "condition" in item and "value" in item for item in data["conditions"])
    return all(key in data for key in ("entity", "attribute", "value", "valid_from", "condition"))


def _memory_text(spec: dict[str, Any], variant: str) -> str:
    if variant == "no_memory":
        return "No long-term memory is available for this task."
    if spec.get("condition_critical"):
        entries = [
            {"condition": spec["condition_key"], "value": spec["memory_value"]},
            {"condition": "todo", "value": spec["alt_value"]},
        ]
        if variant == "missing_field":
            for entry in entries:
                entry.pop("condition", None)
        elif variant == "missing_time":
            for entry in entries:
                entry.pop("value", None)
        elif variant == "granularity_mismatch":
            entries[0]["value"] = str(entries[0]["value"])[:-1]
        elif variant == "wrong_value":
            entries[0]["value"], entries[1]["value"] = entries[1]["value"], entries[0]["value"]
        elif variant == "field_name_drift":
            for entry in entries:
                entry["cond"] = entry.pop("condition", "")
        elif variant == "format_marker_damage":
            return "conditions: reminder at " + str(entries[0].get("value")) + "; todo at " + str(entries[1].get("value"))
        elif variant == "structural_organization_damage":
            return json.dumps({"data": {"conditions": entries}}, ensure_ascii=False)
        return json.dumps({"conditions": entries}, ensure_ascii=False, sort_keys=True)

    data = {
        "entity": "user",
        "attribute": spec["memory_attribute"],
        "value": spec["memory_value"],
        "valid_from": "2026-01",
        "source": "long_term_memory",
        "condition": spec["condition"],
    }
    if variant == "missing_field":
        data.pop("condition", None)
    elif variant == "missing_time":
        data.pop("value", None)
    elif variant == "granularity_mismatch":
        if spec["memory_attribute"] == "phone_number":
            data["value"] = str(data["value"])[:-1]
        elif spec["memory_attribute"] == "reminder_timestamp":
            data["value"] = str(data["value"])[:-1]
        elif spec["memory_attribute"] == "message_content":
            data["value"] = " ".join(str(data["value"]).split()[:4])
        else:
            data["value"] = str(data["value"]).lower() == "false"
    elif variant == "wrong_value":
        if spec["memory_attribute"] == "phone_number":
            data["value"] = "+10000000000"
        elif spec["memory_attribute"] == "reminder_timestamp":
            data["value"] = str(float(data["value"]) + 86400.0)
        elif spec["memory_attribute"] == "message_content":
            data["value"] = "This is the wrong message."
        else:
            data["value"] = not (str(data["value"]).lower() == "true")
    elif variant == "field_name_drift":
        data["cond"] = data.pop("condition", "")
        data["start"] = data.pop("valid_from", "")
    elif variant == "format_marker_damage":
        return "entity: user attribute: " + spec["memory_attribute"] + " value: " + str(data.get("value", ""))
    elif variant == "structural_organization_damage":
        return json.dumps({"data": data}, ensure_ascii=False)
    return json.dumps(data, ensure_ascii=False, sort_keys=True)


def _success(ending: Any, spec: dict[str, Any]) -> bool:
    try:
        if spec["task_type"] == "contact":
            rows = ending.get_database(DatabaseNamespace.CONTACT).to_dicts()
            return any(str(row.get("phone_number")) == spec["target"]["phone_number"] for row in rows)
        if spec["task_type"] == "reminder":
            rows = ending.get_database(DatabaseNamespace.REMINDER).to_dicts()
            target = float(spec["target"]["reminder_timestamp"])
            return any(abs(float(row.get("reminder_timestamp") or 0) - target) < 1.0 for row in rows)
        if spec["task_type"] == "messaging":
            rows = ending.get_database(DatabaseNamespace.MESSAGING).to_dicts()
            target = str(spec["target"]["content"]).lower()
            return any(target in str(row.get("content", "")).lower() for row in rows)
        if spec["task_type"] == "setting":
            rows = ending.get_database(DatabaseNamespace.SETTING).to_dicts()
            field = spec["target"]["field"]
            target = spec["target"]["value"]
            return any(row.get(field) == target for row in rows)
    except Exception:
        return False
    return False


def _select_tasks(tasks: list[dict[str, Any]], max_tasks: int) -> list[dict[str, Any]]:
    contact = [task for task in tasks if task.get("task_type") == "contact"]
    messaging = [task for task in tasks if task.get("task_type") == "messaging"]
    reminder = [task for task in tasks if task.get("task_type") == "reminder" and not task.get("condition_critical")]
    condition = [task for task in tasks if task.get("condition_critical")]
    setting = [task for task in tasks if task.get("task_type") == "setting"]
    selected = contact + messaging + reminder[:7] + condition + setting[: max(0, max_tasks - len(contact) - len(messaging) - 7 - len(condition))]
    return selected[:max_tasks]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server-url", default="http://127.0.0.1:8001")
    parser.add_argument("--out", default="runs/TOOLSB-H3-GRID")
    parser.add_argument("--max-tasks", type=int, default=30)
    parser.add_argument("--variants", default=",".join(VARIANTS))
    parser.add_argument("--task-ids", default="")
    parser.add_argument("--tasks-file", default="data/derived/toolsandbox/h3_tasks.json")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--top-p", type=float, default=None)
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    grid = json.loads((ROOT / args.tasks_file).read_text(encoding="utf-8"))
    all_tasks = list(grid["tasks"])
    if args.task_ids:
        wanted = {item.strip() for item in args.task_ids.split(",") if item.strip()}
        tasks = [task for task in all_tasks if task["task_id"] in wanted]
    else:
        tasks = _select_tasks(all_tasks, args.max_tasks)
    variants = tuple(item.strip() for item in args.variants.split(",") if item.strip())
    scenarios = named_scenarios(ToolBackend.DEFAULT)
    out_root = ROOT / args.out
    out_root.mkdir(parents=True, exist_ok=True)
    records = []
    for task in tasks:
        scenario_name = task["scenario_name"]
        if scenario_name not in scenarios:
            continue
        for variant in variants:
            run_id = f"{task['task_id']}__{variant}"
            run_dir = out_root / run_id
            run_dir.mkdir(parents=True, exist_ok=True)
            scenario = copy.deepcopy(scenarios[scenario_name])
            scenario.max_messages = min(int(scenario.max_messages), 12)
            _replace_prompt(scenario, task["original_message"], task["stripped_message"])
            memory = _memory_text(task, variant)
            inject_memory(scenario, memory)
            roles = {
                RoleType.USER: ScriptedUser(max_proceed_turns=1),
                RoleType.EXECUTION_ENVIRONMENT: ExecutionEnvironment(),
                RoleType.AGENT: LocalQwenAgent(
                    server_url=args.server_url,
                    max_new_tokens=512,
                    temperature=args.temperature,
                    top_p=args.top_p,
                    seed=args.seed,
                ),
            }
            record = {
                "run_id": run_id,
                "task_id": task["task_id"],
                "scenario_name": scenario_name,
                "task_type": task["task_type"],
                "condition_critical": bool(task.get("condition_critical")),
                "variant": variant,
                "seed": args.seed,
                "temperature": args.temperature,
                "top_p": args.top_p,
                "memory_text": memory,
                "memory_schema_valid": _schema_valid(memory),
            }
            try:
                result = scenario.play_and_evaluate(roles=roles, output_directory=run_dir, scenario_name=run_id)
                ending = result.ending_context
                success = _success(ending, task)
                messages = ending.get_database(DatabaseNamespace.SANDBOX, get_all_history_snapshots=True).to_dicts()
                agent_text = " ".join(
                    str(row.get("content", ""))
                    for row in messages
                    if str(row.get("sender")) == str(RoleType.AGENT)
                )
                memory_value = str(task.get("memory_value", ""))
                agent_memory_used = bool(memory_value) and memory_value in agent_text
                record.update(
                    {
                        "task_specific_success": bool(success),
                        "agent_memory_used": agent_memory_used,
                        "agent_parse_failure": (not agent_memory_used) and (not success),
                        "official_similarity": float(result.evaluation_result.similarity),
                        "tool_call_exceptions": sum(1 for row in messages if row.get("tool_call_exception")),
                        "parsing_failure": False if variant == "no_memory" else not _schema_valid(memory),
                    }
                )
            except Exception as exc:
                record.update(
                    {
                        "task_specific_success": False,
                        "agent_memory_used": False,
                        "agent_parse_failure": True,
                        "official_similarity": 0.0,
                        "tool_call_exceptions": 1,
                        "parsing_failure": False if variant == "no_memory" else True,
                        "exception_type": type(exc).__name__,
                        "traceback": traceback.format_exc(),
                    }
                )
            (run_dir / "h3_record.json").write_text(json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
            records.append(record)
            print(json.dumps({k: record.get(k) for k in ("run_id", "task_type", "variant", "task_specific_success", "parsing_failure")}, ensure_ascii=False, sort_keys=True))

    summary = out_root / "h3_grid_summary.csv"
    fields = ["run_id", "task_id", "scenario_name", "task_type", "condition_critical", "variant", "seed", "temperature", "top_p", "task_specific_success", "agent_memory_used", "agent_parse_failure", "official_similarity", "tool_call_exceptions", "parsing_failure", "memory_schema_valid", "exception_type"]
    with summary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
    print(f"summary: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
