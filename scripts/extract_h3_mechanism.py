"""Post-hoc mechanism metrics from H3 run trajectories."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import re
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _specs() -> dict[str, dict[str, Any]]:
    specs: dict[str, dict[str, Any]] = {}
    for relative in ("data/derived/toolsandbox/h3_tasks.json", "data/derived/toolsandbox/h3_tasks_v3.json"):
        path = ROOT / relative
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            specs.update({task["task_id"]: task for task in data["tasks"]})
    return specs


def _target_text(spec: dict[str, Any]) -> str:
    target = spec.get("target", {})
    for key in ("phone_number", "reminder_timestamp", "content", "value"):
        if key in target:
            if key == "reminder_timestamp":
                return str(int(float(target[key])))
            return str(target[key])
    return ""


def _collect_values(value: Any) -> list[str]:
    out: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {"value", "reminder_timestamp"}:
                out.append(str(item))
            else:
                out.extend(_collect_values(item))
    elif isinstance(value, list):
        for item in value:
            out.extend(_collect_values(item))
    return out


def _memory_values(memory_text: str) -> list[str]:
    try:
        data = json.loads(memory_text)
    except json.JSONDecodeError:
        return re.findall(r"value:\s*([^\s,;]+)", memory_text)
    return _collect_values(data)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", nargs="+", required=True)
    parser.add_argument("--summary", required=True)
    parser.add_argument("--out-json", default="experiments/h3_mechanism.json")
    parser.add_argument("--out-md", default="experiments/H3_MECHANISM.md")
    parser.add_argument("--out-rows", default="")
    args = parser.parse_args()
    specs = _specs()
    run_dirs = [pathlib.Path(item) for item in args.run_dir]
    rows = list(csv.DictReader(open(args.summary, encoding="utf-8")))
    enriched = []
    for row in rows:
        task = specs.get(row["task_id"], {})
        target = _target_text(task)
        record_path = next(
            (run_dir / row["run_id"] / "h3_record.json" for run_dir in run_dirs
             if (run_dir / row["run_id"] / "h3_record.json").exists()),
            run_dirs[0] / row["run_id"] / "h3_record.json",
        )
        context_path = next(
            (run_dir / row["run_id"] / "trajectories" / row["run_id"] / "execution_context.json" for run_dir in run_dirs
             if (run_dir / row["run_id"] / "trajectories" / row["run_id"] / "execution_context.json").exists()),
            run_dirs[0] / row["run_id"] / "trajectories" / row["run_id"] / "execution_context.json",
        )
        memory_values = []
        if record_path.exists():
            try:
                memory_values = _memory_values(json.loads(record_path.read_text(encoding="utf-8")).get("memory_text", ""))
            except Exception:
                memory_values = []
        agent_text = ""
        if context_path.exists():
            try:
                context = json.loads(context_path.read_text(encoding="utf-8"))
                messages = context.get("_dbs", {}).get("SANDBOX", [])
                agent_text = " ".join(
                    str(message.get("content", ""))
                    for message in messages
                    if str(message.get("sender")) == "AGENT"
                )
            except Exception:
                agent_text = ""
        memory_referenced = any(value and value in agent_text for value in memory_values)
        correct_fact_in_output = bool(target) and target in agent_text
        enriched.append(
            {
                **row,
                "target_value": target,
                "memory_referenced": memory_referenced,
                "correct_fact_in_output": correct_fact_in_output,
                "fact_utilization_correct": row["task_specific_success"] == "True",
            }
        )
    variants = sorted({row["variant"] for row in enriched})
    if args.out_rows:
        fields = [
            "run_id", "task_id", "task_type", "variant", "condition_critical",
            "task_specific_success", "memory_referenced", "correct_fact_in_output",
            "fact_utilization_correct", "memory_schema_valid", "parsing_failure",
            "tool_call_exceptions", "target_value",
        ]
        with open(args.out_rows, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(enriched)
    agg = {}
    for variant in variants:
        sub = [row for row in enriched if row["variant"] == variant]
        agg[variant] = {
            "n": len(sub),
            "memory_referenced_rate": sum(row["memory_referenced"] for row in sub) / len(sub),
            "correct_fact_in_output_rate": sum(row["correct_fact_in_output"] for row in sub) / len(sub),
            "fact_utilization_correct_rate": sum(row["fact_utilization_correct"] for row in sub) / len(sub),
            "schema_valid_rate": sum(row["memory_schema_valid"] == "True" for row in sub) / len(sub),
        }
    pathlib.Path(args.out_json).write_text(json.dumps({"aggregate": agg}, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# H3 Mechanism Metrics",
        "",
        "| variant | n | memory referenced | correct fact in output | fact utilization correct | schema valid |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for variant in variants:
        item = agg[variant]
        lines.append(
            f"| {variant} | {item['n']} | {item['memory_referenced_rate']:.2f} | "
            f"{item['correct_fact_in_output_rate']:.2f} | {item['fact_utilization_correct_rate']:.2f} | "
            f"{item['schema_valid_rate']:.2f} |"
        )
    lines += [
        "",
        "- **memory referenced**：agent 消息中出现 memory 中的值（correct 或 corrupted）。",
        "- **correct fact in output**：agent 消息中出现正确 target value。",
        "- **fact utilization correct**：任务约束检查通过。",
        "- **schema valid**：memory JSON 结构合法；与 agent 行为分开。",
        "",
        "> 这是 post-hoc 代理指标，不是内部注意/读取的因果证明。",
    ]
    pathlib.Path(args.out_md).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(agg, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
