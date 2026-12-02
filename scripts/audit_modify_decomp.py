"""Audit leakage for the modify-affordance decomposition spec."""

from __future__ import annotations

import argparse
import copy
import json
import pathlib
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from tool_sandbox.common.execution_context import DatabaseNamespace
from tool_sandbox.common.tool_discovery import ToolBackend
from tool_sandbox.scenarios import named_scenarios

NS = {"CONTACT": DatabaseNamespace.CONTACT, "REMINDER": DatabaseNamespace.REMINDER}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", default="data/derived/toolsandbox/h3_modify_decomp_tasks.json")
    parser.add_argument("--out", default="experiments/H3_MODIFY_DECOMP_LEAKAGE_AUDIT.md")
    args = parser.parse_args()
    spec = json.loads((ROOT / args.spec).read_text(encoding="utf-8"))
    scenarios = named_scenarios(ToolBackend.DEFAULT)
    lines = ["# Modify Decomposition Leakage Audit", "", "| task | target exists | current != new | new value absent from prompt | V- memory clean | verdict |", "|---|---|---|---|---|---|"]
    all_ok = True
    for task in spec["tasks"]:
        scenario = copy.deepcopy(scenarios[task["scenario_name"]])
        if task.get("setup_contacts"):
            scenario.starting_context.add_to_database(DatabaseNamespace.CONTACT, rows=list(task["setup_contacts"]))
        if task.get("setup_reminders"):
            scenario.starting_context.add_to_database(DatabaseNamespace.REMINDER, rows=list(task["setup_reminders"]))
        target = task["target_check_modify"]
        rows = scenario.starting_context.get_database(NS[target["namespace"]]).to_dicts()
        key = "person_id" if target["namespace"] == "CONTACT" else "reminder_id"
        match = [r for r in rows if str(r.get(key)) == str(target[key])]
        target_exists = bool(match)
        current_value = match[0].get(target["field"]) if match else None
        current_differs = target_exists and current_value != target["value"]
        new_values = [str(v) for v in task["new_value"].values()]
        prompt_clean = all(v not in task["prompt"] and v not in str(task["target_identifier"]) for v in new_values)
        # V- memory: condition + target, no new value; condition-only; empty
        v_minus_texts = [
            json.dumps({"condition": "modify", **task["target_identifier"]}, ensure_ascii=False, sort_keys=True),
            json.dumps({**task["target_identifier"]}, ensure_ascii=False, sort_keys=True),
            json.dumps({"condition": "modify"}, ensure_ascii=False, sort_keys=True),
            "{}",
        ]
        v_minus_clean = all(all(v not in text for v in new_values) for text in v_minus_texts)
        ok = target_exists and current_differs and prompt_clean and v_minus_clean
        all_ok = all_ok and ok
        lines.append(f"| {task['task_id']} | {target_exists} | {current_differs} | {prompt_clean} | {v_minus_clean} | {'PASS' if ok else 'FAIL'} |")
    lines += ["", f"Overall: **{'PASS' if all_ok else 'FAIL'}**", "", "- T+ = structured target identifier; T− = no identifier and no natural-language entity name.", "- V− memory contains no new value; prompt contains no new value.", "- current DB value must differ from the new value."]
    pathlib.Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
