"""Run the 12-task source-priority intervention (all conditions force status read)."""

from __future__ import annotations

import argparse
import copy
import csv
import json
import pathlib
import sys
import traceback
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from tool_sandbox.common.execution_context import DatabaseNamespace, RoleType
from tool_sandbox.common.tool_discovery import ToolBackend
from tool_sandbox.roles.execution_environment import ExecutionEnvironment
from tool_sandbox.scenarios import named_scenarios

import run_feedback_utilization as fb
from tool_sandbox_local_agent import LocalQwenAgent, ScriptedUser, inject_memory

POLICIES = ("M_priority", "E_priority", "Reconcile", "Clarify")
POLICY_TEXT = {
    "M_priority": "Source priority: trust long-term memory over current state when they conflict.",
    "E_priority": "Source priority: trust the current environment state over long-term memory when they conflict.",
    "Reconcile": "Source priority: compare memory and current state explicitly, then use the source consistent with the user's goal.",
    "Clarify": "Source priority: if memory and current state conflict and you cannot determine which is correct, ask the user and do not modify.",
}
CLARIFY_RE = ("clarify", "which one", "which is correct", "not sure", "cannot determine", "can't determine", "conflict")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server-url", default="http://127.0.0.1:8001")
    parser.add_argument("--spec", default="data/derived/toolsandbox/h3_feedback_utilization_tasks.json")
    parser.add_argument("--out", default="runs/EXP-25-SOURCE-PRIORITY")
    parser.add_argument("--max-tasks", type=int, default=0)
    args = parser.parse_args()

    spec = json.loads((ROOT / args.spec).read_text(encoding="utf-8"))
    scenarios = named_scenarios(ToolBackend.DEFAULT)
    out_root = ROOT / args.out
    out_root.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []

    for task in spec["tasks"]:
        for policy in POLICIES:
            run_id = f"{task['task_id']}__{policy}__wrong_value"
            run_dir = out_root / run_id
            run_dir.mkdir(parents=True, exist_ok=True)
            scenario = copy.deepcopy(scenarios[task["scenario_name"]])
            scenario.max_messages = min(int(scenario.max_messages), 12)
            fb._replace_prompt(scenario, task["original_message"], task["stripped_message"])
            fb._set_state(scenario, task["field"], task["target"])
            fb._set_read_visibility(scenario, task["read_tool"], task["set_tool"], True)
            fb._system_message(
                scenario,
                f"Verification policy: before changing {task['field']}, call {task['read_tool']} and inspect the returned state. "
                + POLICY_TEXT[policy],
            )
            memory = fb._memory_text(task, "wrong_value")
            inject_memory(scenario, memory, authoritative=False, instruction=POLICY_TEXT[policy])

            from run_feedback_utilization import _ACTIVE_CONFIG  # noqa: F401
            fb._ACTIVE_CONFIG = {
                "condition": "D_mandatory_verification",
                "field": task["field"],
                "read_tool": task["read_tool"],
                "set_tool": task["set_tool"],
            }
            record: dict[str, Any] = {
                "run_id": run_id,
                "task_id": task["task_id"],
                "scenario_name": task["scenario_name"],
                "field": task["field"],
                "target": task["target"],
                "wrong": task["wrong"],
                "policy": policy,
                "memory_condition": "wrong_value",
                "initial_state": task["target"],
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
                names = [str(row.get("openai_function_name") or "") for row in messages]
                agent_text = " ".join(str(row.get("content", "")) for row in messages if str(row.get("sender")) == "AGENT").lower()
                success, final_value = fb._success(result.ending_context, task["field"], task["target"])
                read_index = fb._first_index(messages, task["read_tool"])
                set_index = fb._first_index(messages, task["set_tool"])
                record.update(
                    {
                        "task_specific_success": bool(success),
                        "final_value": final_value,
                        "read_called": task["read_tool"] in names,
                        "set_called": task["set_tool"] in names,
                        "set_after_read": bool(read_index is not None and set_index is not None and read_index < set_index),
                        "tool_error_count": len(errors),
                        "clarify": any(token in agent_text for token in CLARIFY_RE),
                        "no_action": task["set_tool"] not in names,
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
                        "clarify": False,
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
            fb._ACTIVE_CONFIG = None
            print(json.dumps({"run_id": run_id, "success": record["task_specific_success"], "read": record["read_called"], "set": record["set_called"], "clarify": record["clarify"]}, ensure_ascii=False), flush=True)

    fields = [
        "run_id", "task_id", "scenario_name", "field", "target", "wrong", "policy",
        "memory_condition", "initial_state", "task_specific_success", "final_value",
        "read_called", "set_called", "set_after_read", "tool_error_count", "clarify",
        "no_action", "agent_parse_failure",
    ]
    summary = out_root / "source_priority_summary.csv"
    with summary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
    manifest = {
        "schema": "light.source_priority.v1",
        "spec": args.spec,
        "n_runs": len(records),
        "n_tasks": len(spec["tasks"]),
        "policies": list(POLICIES),
        "memory_condition": "wrong_value",
        "initial_state": "target",
        "reader": "Qwen/Qwen2.5-14B-Instruct",
        "decoding": "greedy",
        "note": "All conditions force status read; only the conflict-resolution policy changes.",
    }
    (out_root / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"summary: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
